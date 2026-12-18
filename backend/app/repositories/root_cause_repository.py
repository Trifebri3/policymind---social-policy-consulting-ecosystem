"""Repository for Sprint 5A Root Cause Analysis persistence and review audit."""

from datetime import UTC, datetime
import math
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    AlternativeExplanationRecord,
    AnalysisAssumptionRecord,
    CandidateEvidenceLinkRecord,
    CandidatePathRecord,
    EvidenceGapRecord,
    ExpertReviewRecord,
    FactorAssessmentRecord,
    RootCauseAnalysisRecord,
    RootCauseCandidateRecord,
)
from app.schemas.nlp.root_cause import (
    AlternativeExplanationSchema,
    CandidateReviewRequest,
    EvidenceGapSchema,
    ExpertReviewSchema,
    PaginatedAnalysesResponse,
    PaginatedCandidatesResponse,
    RootCauseAnalysisSummary,
    RootCauseCandidateSchema,
)


class RootCauseRepository:
    """Data-access layer for RootCauseAnalysis and related entities."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def save_analysis_bundle(
        self,
        analysis: RootCauseAnalysisRecord,
        candidates: list[RootCauseCandidateRecord],
        assessments: list[FactorAssessmentRecord],
        ev_links: list[CandidateEvidenceLinkRecord],
        paths: list[CandidatePathRecord],
        alternatives: list[AlternativeExplanationRecord],
        assumptions: list[AnalysisAssumptionRecord],
        gaps: list[EvidenceGapRecord],
    ) -> None:
        self._db.add(analysis)
        self._db.flush()
        for obj in candidates + assessments + ev_links + paths + alternatives + assumptions + gaps:
            self._db.add(obj)
        self._db.commit()

    def get_analysis(self, analysis_id: str) -> RootCauseAnalysisRecord | None:
        return self._db.execute(
            select(RootCauseAnalysisRecord).where(RootCauseAnalysisRecord.analysis_id == analysis_id)
        ).scalar_one_or_none()

    def list_analyses(self, page: int = 1, page_size: int = 20) -> PaginatedAnalysesResponse:
        total = self._db.execute(select(func.count(RootCauseAnalysisRecord.id))).scalar_one()
        rows = (
            self._db.execute(
                select(RootCauseAnalysisRecord)
                .order_by(RootCauseAnalysisRecord.created_at.desc(), RootCauseAnalysisRecord.id.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .scalars()
            .all()
        )
        items = [
            RootCauseAnalysisSummary(
                analysis_id=r.analysis_id,
                issue_id=r.issue_id,
                issue_query=r.issue_query,
                resolved_issue_name=r.resolved_issue_name,
                analysis_status=r.analysis_status,
                validation_status=r.validation_status,
                review_status=r.review_status,
                publication_status=r.publication_status,
                algorithm_version=r.algorithm_version,
                created_at=r.created_at,
            )
            for r in rows
        ]
        return PaginatedAnalysesResponse(items=items, total=total, page=page, page_size=page_size)

    def get_candidate(self, candidate_id: str) -> RootCauseCandidateRecord | None:
        return self._db.execute(
            select(RootCauseCandidateRecord).where(RootCauseCandidateRecord.candidate_id == candidate_id)
        ).scalar_one_or_none()

    def list_candidates(self, analysis_id: str, page: int = 1, page_size: int = 20) -> PaginatedCandidatesResponse:
        total = self._db.execute(
            select(func.count(RootCauseCandidateRecord.id)).where(
                RootCauseCandidateRecord.analysis_id == analysis_id
            )
        ).scalar_one()
        rows = (
            self._db.execute(
                select(RootCauseCandidateRecord)
                .where(RootCauseCandidateRecord.analysis_id == analysis_id)
                .order_by(RootCauseCandidateRecord.rank_order.asc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .scalars()
            .all()
        )
        items = [
            RootCauseCandidateSchema(
                candidate_id=r.candidate_id,
                analysis_id=r.analysis_id,
                entity_id=r.entity_id,
                factor_name=r.factor_name,
                factor_role=r.factor_role,  # type: ignore[arg-type]
                classification_method=r.classification_method,
                classification_rationale=r.classification_rationale,
                supporting_relation_ids=list(r.supporting_relation_ids_json or []),
                rank_order=r.rank_order,
                composite_rank_score=r.composite_rank_score,
                ranking_profile=r.ranking_profile,
                limitations=list(r.limitations_json or []),
                extraction_status=r.extraction_status,
                validation_status=r.validation_status,
                review_status=r.review_status,
                publication_status=r.publication_status,
            )
            for r in rows
        ]
        return PaginatedCandidatesResponse(
            analysis_id=analysis_id,
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )

    def list_evidence_gaps(self, analysis_id: str) -> list[EvidenceGapSchema]:
        rows = (
            self._db.execute(
                select(EvidenceGapRecord).where(EvidenceGapRecord.analysis_id == analysis_id)
            )
            .scalars()
            .all()
        )
        return [
            EvidenceGapSchema(
                gap_id=r.gap_id,
                gap_type=r.gap_type,
                description=r.description,
                affected_candidate_ids=list(r.affected_candidate_ids_json or []),
                why_it_matters=r.why_it_matters,
                suggested_information_needed=r.suggested_information_needed,
            )
            for r in rows
        ]

    def list_alternatives(self, analysis_id: str) -> list[AlternativeExplanationSchema]:
        rows = (
            self._db.execute(
                select(AlternativeExplanationRecord).where(
                    AlternativeExplanationRecord.analysis_id == analysis_id
                )
            )
            .scalars()
            .all()
        )
        return [
            AlternativeExplanationSchema(
                alternative_id=r.alternative_id,
                explanation_summary=r.explanation_summary,
                candidate_ids=list(r.candidate_ids_json or []),
                supporting_evidence=list(r.supporting_evidence_json or []),
                contradicting_evidence=list(r.contradicting_evidence_json or []),
                assumptions=list(r.assumptions_json or []),
                limitations=list(r.limitations_json or []),
                missing_information=list(r.missing_information_json or []),
            )
            for r in rows
        ]

    def review_candidate(
        self,
        candidate: RootCauseCandidateRecord,
        payload: CandidateReviewRequest,
    ) -> ExpertReviewSchema:
        prev_status = candidate.review_status
        candidate.review_status = payload.decision
        candidate.validation_status = payload.validation_status
        candidate.updated_at = datetime.now(UTC)

        review = ExpertReviewRecord(
            review_id=f"REV-{uuid.uuid4().hex[:12].upper()}",
            candidate_id=candidate.candidate_id,
            reviewer_id=payload.reviewer_id,
            decision=payload.decision,
            previous_status=prev_status,
            new_status=payload.decision,
            reviewer_notes=payload.reviewer_notes,
            evidence_references_json=payload.evidence_references,
        )
        self._db.add(review)
        self._db.commit()
        self._db.refresh(review)

        return ExpertReviewSchema(
            review_id=review.review_id,
            candidate_id=review.candidate_id,
            reviewer_id=review.reviewer_id,
            decision=review.decision,
            previous_status=review.previous_status,
            new_status=review.new_status,
            reviewer_notes=review.reviewer_notes,
            evidence_references=list(review.evidence_references_json or []),
            created_at=review.created_at,
        )
