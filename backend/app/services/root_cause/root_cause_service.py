"""Orchestration service for Sprint 5A Root Cause Analysis Engine."""

from datetime import UTC, datetime
import time
import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import (
    AlternativeExplanationRecord,
    AnalysisAssumptionRecord,
    CandidateEvidenceLinkRecord,
    CandidatePathRecord,
    EvidenceGapRecord,
    FactorAssessmentRecord,
    RootCauseAnalysisRecord,
    RootCauseCandidateRecord,
)
from app.repositories.root_cause_repository import RootCauseRepository
from app.schemas.nlp.root_cause import (
    AlternativeExplanationSchema,
    CandidateReviewRequest,
    EvidenceGapSchema,
    ExpertReviewSchema,
    PaginatedAnalysesResponse,
    PaginatedCandidatesResponse,
    RootCauseAnalyzeRequest,
    RootCauseReportSchema,
)
from app.services.graph.graph_repository import GraphRepository
from app.services.root_cause.alternative_analyzer import build_alternative_explanations
from app.services.root_cause.candidate_ranker import (
    rank_candidates,
    run_sensitivity_analysis,
)
from app.services.root_cause.contradiction_detector import detect_contradictions
from app.services.root_cause.evidence_assessor import assess_candidate_evidence
from app.services.root_cause.evidence_gap_detector import detect_evidence_gaps
from app.services.root_cause.factor_classifier import classify_factor_role
from app.services.root_cause.graph_retriever import retrieve_upstream_candidates
from app.services.root_cause.issue_resolver import RootCauseError, resolve_target_issue
from app.services.root_cause.report_builder import (
    RCA_ALGORITHM_VERSION,
    build_root_cause_report,
)


class RootCauseService:
    """Coordinates end-to-end evidence-grounded Root Cause Analysis and expert review."""

    def __init__(self, settings: Settings, db: Session, graph_repo: GraphRepository) -> None:
        self._settings = settings
        self._db = db
        self._graph_repo = graph_repo
        self._repo = RootCauseRepository(db)

    def analyze(self, request: RootCauseAnalyzeRequest) -> RootCauseReportSchema:
        if self._settings.app_env == "production" and request.include_unreviewed_candidates:
            raise RootCauseError(
                "AUTHORIZATION_REQUIRED",
                "Including unreviewed candidates in production requires authorization.",
                status_code=403,
            )

        t0 = time.perf_counter()
        analysis_id = f"RCA-{uuid.uuid4().hex[:12].upper()}"
        snapshot_ref = f"graph_snap_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"

        try:
            resolution = resolve_target_issue(
                self._graph_repo,
                issue_id=request.issue_id,
                issue_query=request.issue_query,
                domain_filters=request.domain_filters,
            )
        except RootCauseError:
            raise

        if resolution.resolved_node is None:
            return RootCauseReportSchema(
                analysis_id=analysis_id,
                status="selection_required",
                target_issue={"original_query": request.issue_query, "resolved": False},
                ambiguous_candidates=resolution.ambiguous_candidates,
                limitations=[
                    "Multiple ambiguous Issue nodes matched the query; explicit user selection of issue_id is required."
                ],
                algorithm_version=RCA_ALGORITHM_VERSION,
                configuration_snapshot=request.model_dump(mode="json"),
                graph_snapshot_reference=snapshot_ref,
                execution_ms=round((time.perf_counter() - t0) * 1000.0, 4),
                created_at=datetime.now(UTC),
            )

        target_issue = resolution.resolved_node
        raw_candidates = retrieve_upstream_candidates(self._graph_repo, target_issue, request)

        built_candidates = []
        for entity_id, raw_cand in raw_candidates.items():
            cand_id = f"RCC-{uuid.uuid4().hex[:12].upper()}"
            cls_res = classify_factor_role(raw_cand)
            assessments, ev_items = assess_candidate_evidence(self._db, raw_cand, request)
            limitations = ["Not yet validated by a domain expert."]
            if not ev_items:
                limitations.append("No direct evidence quotations retrieved.")

            from app.schemas.nlp.root_cause import RootCauseCandidateSchema

            built_candidates.append(
                RootCauseCandidateSchema(
                    candidate_id=cand_id,
                    analysis_id=analysis_id,
                    entity_id=entity_id,
                    factor_name=raw_cand.node.canonical_name,
                    factor_role=cls_res.factor_role,
                    classification_method=cls_res.classification_method,
                    classification_rationale=cls_res.classification_rationale,
                    supporting_relation_ids=cls_res.supporting_relation_ids,
                    rank_order=1,
                    composite_rank_score=0.0,
                    ranking_profile=request.ranking_profile,
                    assessments=assessments,
                    evidence_links=ev_items,
                    paths=raw_cand.paths,
                    limitations=limitations,
                    validation_status=cls_res.validation_status,
                )
            )

        ranked_candidates = rank_candidates(built_candidates, profile=request.ranking_profile)
        sensitivity = run_sensitivity_analysis(ranked_candidates)
        contradictions = detect_contradictions(ranked_candidates, raw_candidates, request)
        alternatives = build_alternative_explanations(ranked_candidates, contradictions)
        gaps = detect_evidence_gaps(ranked_candidates)

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 4)
        report = build_root_cause_report(
            analysis_id=analysis_id,
            target_issue=target_issue,
            resolution_candidates=resolution.ambiguous_candidates,
            candidates=ranked_candidates,
            contradictions=contradictions,
            alternatives=alternatives,
            evidence_gaps=gaps,
            request=request,
            sensitivity=sensitivity,
            graph_snapshot_reference=snapshot_ref,
            execution_ms=elapsed_ms,
        )

        # Persist immutable analysis bundle
        analysis_rec = RootCauseAnalysisRecord(
            analysis_id=analysis_id,
            issue_id=target_issue.id,
            issue_query=request.issue_query,
            resolved_issue_name=target_issue.canonical_name,
            location_id=request.location_id,
            geographic_scope=request.geographic_scope,
            domain_filters_json=request.domain_filters or [],
            time_period_start=request.time_period.start.isoformat() if (request.time_period and request.time_period.start) else None,
            time_period_end=request.time_period.end.isoformat() if (request.time_period and request.time_period.end) else None,
            algorithm_version=RCA_ALGORITHM_VERSION,
            configuration_snapshot_json=report.configuration_snapshot,
            graph_snapshot_reference=snapshot_ref,
            report_json=report.model_dump(mode="json"),
            created_by=request.created_by,
        )

        cand_recs: list[RootCauseCandidateRecord] = []
        assess_recs: list[FactorAssessmentRecord] = []
        ev_recs: list[CandidateEvidenceLinkRecord] = []
        path_recs: list[CandidatePathRecord] = []

        for c in ranked_candidates:
            cand_recs.append(
                RootCauseCandidateRecord(
                    candidate_id=c.candidate_id,
                    analysis_id=analysis_id,
                    entity_id=c.entity_id,
                    factor_name=c.factor_name,
                    factor_role=c.factor_role,
                    classification_method=c.classification_method,
                    classification_rationale=c.classification_rationale,
                    supporting_relation_ids_json=c.supporting_relation_ids,
                    rank_order=c.rank_order,
                    composite_rank_score=c.composite_rank_score,
                    ranking_profile=c.ranking_profile,
                    validation_status=c.validation_status,
                    limitations_json=c.limitations,
                )
            )
            for dim, a in c.assessments.items():
                assess_recs.append(
                    FactorAssessmentRecord(
                        assessment_id=f"ASM-{uuid.uuid4().hex[:12].upper()}",
                        candidate_id=c.candidate_id,
                        dimension=dim,
                        value=a.value,
                        numeric_score=a.numeric_score,
                        rationale=a.rationale,
                        supporting_evidence_ids_json=a.supporting_evidence_ids,
                        contradicting_evidence_ids_json=a.contradicting_evidence_ids,
                        assessment_method=a.assessment_method,
                        limitations_json=a.limitations,
                    )
                )
            for ev in c.evidence_links:
                ev_recs.append(
                    CandidateEvidenceLinkRecord(
                        link_id=ev.link_id,
                        candidate_id=c.candidate_id,
                        evidence_id=ev.evidence_id,
                        claim_id=ev.claim_id,
                        document_id=ev.document_id,
                        stance=ev.stance,
                        quote_text=ev.quote_text,
                        source_type=ev.source_type,
                        validation_status=ev.validation_status,
                    )
                )
            for p in c.paths:
                path_recs.append(
                    CandidatePathRecord(
                        path_id=p.path_id,
                        analysis_id=analysis_id,
                        candidate_id=c.candidate_id,
                        hop_count=p.hop_count,
                        node_ids_json=p.node_ids,
                        relationship_ids_json=p.relationship_ids,
                        relationship_types_json=p.relationship_types,
                        causal_statuses_json=p.causal_statuses,
                    )
                )

        alt_recs = [
            AlternativeExplanationRecord(
                alternative_id=a.alternative_id,
                analysis_id=analysis_id,
                explanation_summary=a.explanation_summary,
                candidate_ids_json=a.candidate_ids,
                supporting_evidence_json=a.supporting_evidence,
                contradicting_evidence_json=a.contradicting_evidence,
                assumptions_json=a.assumptions,
                limitations_json=a.limitations,
                missing_information_json=a.missing_information,
            )
            for a in alternatives
        ]
        asm_recs = [
            AnalysisAssumptionRecord(
                assumption_id=f"ASU-{uuid.uuid4().hex[:12].upper()}",
                analysis_id=analysis_id,
                description=txt,
            )
            for txt in report.assumptions
        ]
        gap_recs = [
            EvidenceGapRecord(
                gap_id=g.gap_id,
                analysis_id=analysis_id,
                gap_type=g.gap_type,
                description=g.description,
                affected_candidate_ids_json=g.affected_candidate_ids,
                why_it_matters=g.why_it_matters,
                suggested_information_needed=g.suggested_information_needed,
            )
            for g in gaps
        ]

        self._repo.save_analysis_bundle(
            analysis=analysis_rec,
            candidates=cand_recs,
            assessments=assess_recs,
            ev_links=ev_recs,
            paths=path_recs,
            alternatives=alt_recs,
            assumptions=asm_recs,
            gaps=gap_recs,
        )
        return report

    def list_analyses(self, page: int = 1, page_size: int = 20) -> PaginatedAnalysesResponse:
        return self._repo.list_analyses(page=page, page_size=page_size)

    def get_report(self, analysis_id: str) -> RootCauseReportSchema:
        rec = self._repo.get_analysis(analysis_id)
        if rec is None:
            raise RootCauseError("ANALYSIS_NOT_FOUND", f"Analysis '{analysis_id}' not found.", 404)
        return RootCauseReportSchema(**rec.report_json)

    def list_candidates(self, analysis_id: str, page: int = 1, page_size: int = 20) -> PaginatedCandidatesResponse:
        if self._repo.get_analysis(analysis_id) is None:
            raise RootCauseError("ANALYSIS_NOT_FOUND", f"Analysis '{analysis_id}' not found.", 404)
        return self._repo.list_candidates(analysis_id, page=page, page_size=page_size)

    def list_evidence_gaps(self, analysis_id: str) -> list[EvidenceGapSchema]:
        if self._repo.get_analysis(analysis_id) is None:
            raise RootCauseError("ANALYSIS_NOT_FOUND", f"Analysis '{analysis_id}' not found.", 404)
        return self._repo.list_evidence_gaps(analysis_id)

    def list_alternatives(self, analysis_id: str) -> list[AlternativeExplanationSchema]:
        if self._repo.get_analysis(analysis_id) is None:
            raise RootCauseError("ANALYSIS_NOT_FOUND", f"Analysis '{analysis_id}' not found.", 404)
        return self._repo.list_alternatives(analysis_id)

    def review_candidate(self, candidate_id: str, payload: CandidateReviewRequest) -> ExpertReviewSchema:
        if self._settings.app_env == "production":
            raise RootCauseError(
                "AUTHORIZATION_REQUIRED",
                "Expert review is disabled in production until RBAC authentication is configured.",
                status_code=403,
            )
        cand = self._repo.get_candidate(candidate_id)
        if cand is None:
            raise RootCauseError("CANDIDATE_NOT_FOUND", f"Candidate '{candidate_id}' not found.", 404)
        return self._repo.review_candidate(cand, payload)
