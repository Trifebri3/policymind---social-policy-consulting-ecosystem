"""Orchestration service for Sprint 6A SDG & National Policy Alignment Engine."""

from datetime import datetime, timezone
import time
import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.repositories.alignment_repository import AlignmentRepository
from app.schemas.nlp.alignment import (
    AlignmentAnalyzeRequest,
    AlignmentCandidateReviewRequest,
    AlignmentCandidateSchema,
    AlignmentReportSchema,
    ExpertAlignmentReviewSchema,
    PaginatedAlignmentAnalysesResponse,
    PolicyConflictSchema,
    PolicyGapSchema,
)
from app.services.alignment.alignment_assessor import assess_alignment_dimensions
from app.services.alignment.conflict_detector import detect_policy_conflicts_and_overlaps
from app.services.alignment.context_resolver import AlignmentError, resolve_alignment_context
from app.services.alignment.framework_retriever import retrieve_frameworks_and_policies
from app.services.alignment.gap_analyzer import analyze_policy_gaps
from app.services.alignment.semantic_matcher import match_candidate_text
from app.services.graph.graph_repository import GraphRepository

ALIGNMENT_ALGORITHM_VERSION = "align-6a-v1.0"


class AlignmentService:
    """Runs SDG + Policy alignment, gap/conflict detection, reporting, and expert review."""

    def __init__(self, settings: Settings, db: Session, graph_repo: GraphRepository) -> None:
        self.settings = settings
        self.db = db
        self.graph_repo = graph_repo
        self.repo = AlignmentRepository(db)

    def analyze(self, req: AlignmentAnalyzeRequest) -> AlignmentReportSchema:
        t0 = time.perf_counter()
        analysis_id = f"ALN-{uuid.uuid4().hex[:12].upper()}"

        ctx = resolve_alignment_context(db=self.db, graph_repo=self.graph_repo, req=req)
        retrieved = retrieve_frameworks_and_policies(self.db, req)

        sdg_candidates: list[AlignmentCandidateSchema] = []
        for target in retrieved.sdg_targets:
            text_blob = f"{target.target_code} {target.title} {target.description}"
            match = match_candidate_text(
                query_terms=ctx.keywords,
                candidate_code=target.target_code,
                candidate_text=text_blob,
            )
            if not match.matched:
                continue
            inds = retrieved.sdg_indicators_by_target.get(target.target_id, [])
            cls_val, dims, comp = assess_alignment_dimensions(
                ctx=ctx,
                req=req,
                match=match,
                is_sdg=True,
                jurisdiction="Global",
                legal_status="active",
                has_indicators=bool(inds),
                has_target_populations=True,
                source_verification_status="verified",
                source_type="official_sdg",
                source_refs=[target.target_code],
            )
            sdg_candidates.append(
                AlignmentCandidateSchema(
                    candidate_id=f"ACND-{uuid.uuid4().hex[:10].upper()}",
                    analysis_id=analysis_id,
                    alignment_layer="sdg",
                    target_ref_id=target.target_id,
                    target_code=target.target_code,
                    target_title=target.title,
                    policy_id=None,
                    alignment_classification=cls_val,
                    assessment_status="assessed",
                    evidence_status="source_cited",
                    matching_methods=match.methods,
                    matching_rationale=f"Matched SDG Target {target.target_code} via {', '.join(match.methods)}.",
                    composite_rank_score=comp,
                    dimensions=dims,
                    source_references=[
                        {
                            "target_code": target.target_code,
                            "source_reference": target.source_reference,
                            "indicator_codes": [i.indicator_code for i in inds],
                        }
                    ],
                    source_type="official_sdg",
                    validation_status="unvalidated",
                    review_status="pending",
                )
            )

        if retrieved.framework_found and not sdg_candidates and retrieved.sdg_targets:
            # Explicit no_demonstrated_alignment record distinguishing reviewed-no-match from unsearched
            first_t = retrieved.sdg_targets[0]
            sdg_candidates.append(
                AlignmentCandidateSchema(
                    candidate_id=f"ACND-{uuid.uuid4().hex[:10].upper()}",
                    analysis_id=analysis_id,
                    alignment_layer="sdg",
                    target_ref_id=first_t.target_id,
                    target_code="NONE_MATCHED",
                    target_title="No SDG target matched in reviewed framework version",
                    policy_id=None,
                    alignment_classification="no_demonstrated_alignment",
                    assessment_status="assessed",
                    evidence_status="none",
                    matching_methods=[],
                    matching_rationale="Reviewed imported SDG targets; no lexical/exact match found for query terms.",
                    composite_rank_score=0.0,
                    dimensions={},
                    source_references=[],
                )
            )

        policy_candidates: list[AlignmentCandidateSchema] = []
        for bundle in retrieved.policies:
            doc = bundle.document
            for prov in bundle.provisions:
                match = match_candidate_text(
                    query_terms=ctx.keywords,
                    candidate_code=doc.policy_id,
                    candidate_text=f"{doc.title} {prov.original_text}",
                )
                if not match.matched:
                    continue
                cls_val, dims, comp = assess_alignment_dimensions(
                    ctx=ctx,
                    req=req,
                    match=match,
                    is_sdg=False,
                    jurisdiction=doc.jurisdiction,
                    legal_status=bundle.status_resolution.resolved_status,
                    has_indicators=bool(bundle.indicators),
                    has_target_populations=bool(prov.target_populations),
                    source_verification_status=doc.verification_status,
                    source_type=doc.source_type,
                    source_refs=[doc.policy_id, prov.provision_id],
                )
                policy_candidates.append(
                    AlignmentCandidateSchema(
                        candidate_id=f"ACND-{uuid.uuid4().hex[:10].upper()}",
                        analysis_id=analysis_id,
                        alignment_layer="policy",
                        target_ref_id=prov.provision_id,
                        target_code=f"{doc.document_type}:{doc.policy_id}",
                        target_title=prov.original_text[:200],
                        policy_id=doc.policy_id,
                        alignment_classification=cls_val,
                        assessment_status="assessed",
                        evidence_status="synthetic_only" if doc.source_type == "synthetic" else "source_cited",
                        matching_methods=match.methods,
                        matching_rationale=(
                            f"Matched provision {prov.provision_id} in '{doc.title}' "
                            f"(status: {bundle.status_resolution.resolved_status})."
                        ),
                        composite_rank_score=comp,
                        dimensions=dims,
                        source_references=[
                            {
                                "policy_id": doc.policy_id,
                                "title": doc.title,
                                "provision_id": prov.provision_id,
                                "page_number": prov.page_number,
                                "section_heading": prov.section_heading,
                                "legal_status": bundle.status_resolution.resolved_status,
                            }
                        ],
                        source_type=doc.source_type,
                        validation_status="unvalidated",
                        review_status="pending",
                    )
                )

        sdg_candidates.sort(key=lambda c: -c.composite_rank_score)
        policy_candidates.sort(key=lambda c: -c.composite_rank_score)

        conflicts = detect_policy_conflicts_and_overlaps(retrieved.policies)
        gaps = analyze_policy_gaps(
            ctx=ctx,
            retrieved=retrieved,
            sdg_candidates=sdg_candidates,
            policy_candidates=policy_candidates,
        )

        exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        config_snap = req.model_dump(mode="json")
        report = AlignmentReportSchema(
            analysis_id=analysis_id,
            version=1,
            analysis_context={
                "country": req.country,
                "province": req.province,
                "regency": req.regency,
                "domain_filters": req.domain_filters or [],
                "include_historical_policies": req.include_historical_policies,
                "root_cause_factors_count": len(ctx.root_cause_factors),
                "system_variables_count": len(ctx.system_variables),
            },
            target_problem={
                "issue_id": ctx.issue_id,
                "issue_name": ctx.issue_name,
                "validation_status": ctx.issue_validation_status,
            },
            sdg_alignments=sdg_candidates,
            policy_alignments=policy_candidates,
            policy_gaps=gaps,
            policy_conflicts=conflicts,
            assumptions=[
                "Alignment classification reflects textual and structural relevance, not implementation effectiveness or development impact."
            ],
            limitations=[
                "Repository coverage may not include all national, ministerial, or regional policies.",
                "All alignment candidates remain unvalidated until reviewed by a policy expert.",
            ],
            framework_version=req.framework_version,
            algorithm_version=ALIGNMENT_ALGORITHM_VERSION,
            configuration_snapshot=config_snap,
            execution_ms=exec_ms,
            created_at=datetime.now(timezone.utc),
        )

        self.repo.save_alignment_bundle(
            analysis_id=analysis_id,
            issue_id=ctx.issue_id,
            root_cause_analysis_id=req.root_cause_analysis_id,
            system_thinking_analysis_id=req.system_thinking_analysis_id,
            framework_version=req.framework_version,
            country=req.country,
            province=req.province,
            regency=req.regency,
            algorithm_version=ALIGNMENT_ALGORITHM_VERSION,
            configuration_snapshot=config_snap,
            created_by=req.created_by,
            candidates=sdg_candidates + policy_candidates,
            gaps=gaps,
            conflicts=conflicts,
            report=report,
        )
        return report

    def list_analyses(self, page: int = 1, page_size: int = 20) -> PaginatedAlignmentAnalysesResponse:
        items, total = self.repo.list_analyses(page=page, page_size=page_size)
        return PaginatedAlignmentAnalysesResponse(items=items, total=total, page=page, page_size=page_size)

    def get_report(self, analysis_id: str) -> AlignmentReportSchema:
        rec = self.repo.get_analysis(analysis_id)
        if rec is None:
            raise AlignmentError("ANALYSIS_NOT_FOUND", f"Alignment analysis '{analysis_id}' not found.", 404)
        return AlignmentReportSchema.model_validate(rec.report_json)

    def list_sdg_alignments(self, analysis_id: str) -> list[AlignmentCandidateSchema]:
        if self.repo.get_analysis(analysis_id) is None:
            raise AlignmentError("ANALYSIS_NOT_FOUND", f"Alignment analysis '{analysis_id}' not found.", 404)
        return self.repo.list_candidates(analysis_id, layer="sdg")

    def list_policy_alignments(self, analysis_id: str) -> list[AlignmentCandidateSchema]:
        if self.repo.get_analysis(analysis_id) is None:
            raise AlignmentError("ANALYSIS_NOT_FOUND", f"Alignment analysis '{analysis_id}' not found.", 404)
        return self.repo.list_candidates(analysis_id, layer="policy")

    def list_gaps(self, analysis_id: str) -> list[PolicyGapSchema]:
        if self.repo.get_analysis(analysis_id) is None:
            raise AlignmentError("ANALYSIS_NOT_FOUND", f"Alignment analysis '{analysis_id}' not found.", 404)
        return self.repo.list_gaps(analysis_id)

    def list_conflicts(self, analysis_id: str) -> list[PolicyConflictSchema]:
        if self.repo.get_analysis(analysis_id) is None:
            raise AlignmentError("ANALYSIS_NOT_FOUND", f"Alignment analysis '{analysis_id}' not found.", 404)
        return self.repo.list_conflicts(analysis_id)

    def review_candidate(
        self, candidate_id: str, req: AlignmentCandidateReviewRequest
    ) -> ExpertAlignmentReviewSchema:
        if self.settings.app_env == "production":
            raise AlignmentError(
                "AUTHORIZATION_REQUIRED",
                "Alignment review requires authenticated authorization in production.",
                403,
            )
        res = self.repo.review_candidate(candidate_id, req)
        if res is None:
            raise AlignmentError("CANDIDATE_NOT_FOUND", f"Alignment candidate '{candidate_id}' not found.", 404)
        return res
