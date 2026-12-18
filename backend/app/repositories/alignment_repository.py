"""SQLAlchemy repository for Sprint 6A Alignment Analyses, Gaps, Conflicts, and Reviews."""

from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    AlignmentAnalysisRecord,
    AlignmentAssessmentRecord,
    AlignmentCandidateRecord,
    ExpertAlignmentReviewRecord,
    PolicyConflictRecord,
    PolicyGapRecord,
)
from app.schemas.nlp.alignment import (
    AlignmentAnalysisSummary,
    AlignmentCandidateReviewRequest,
    AlignmentCandidateSchema,
    AlignmentDimensionSchema,
    AlignmentReportSchema,
    ExpertAlignmentReviewSchema,
    PolicyConflictSchema,
    PolicyGapSchema,
)


class AlignmentRepository:
    """Authoritative persistence layer for Sprint 6A alignment analyses and expert reviews."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save_alignment_bundle(
        self,
        *,
        analysis_id: str,
        issue_id: str | None,
        root_cause_analysis_id: str | None,
        system_thinking_analysis_id: str | None,
        framework_version: str,
        country: str,
        province: str | None,
        regency: str | None,
        algorithm_version: str,
        configuration_snapshot: dict[str, Any],
        created_by: str,
        candidates: list[AlignmentCandidateSchema],
        gaps: list[PolicyGapSchema],
        conflicts: list[PolicyConflictSchema],
        report: AlignmentReportSchema,
    ) -> AlignmentAnalysisRecord:
        rec = AlignmentAnalysisRecord(
            analysis_id=analysis_id,
            issue_id=issue_id,
            root_cause_analysis_id=root_cause_analysis_id,
            system_thinking_analysis_id=system_thinking_analysis_id,
            framework_version=framework_version,
            country=country,
            province=province,
            regency=regency,
            version=1,
            source_type="extracted",
            validation_status="unvalidated",
            review_status="pending",
            algorithm_version=algorithm_version,
            configuration_snapshot_json=configuration_snapshot,
            report_json=report.model_dump(mode="json"),
            created_by=created_by,
        )
        self.db.add(rec)

        for cand in candidates:
            self.db.add(
                AlignmentCandidateRecord(
                    candidate_id=cand.candidate_id,
                    analysis_id=analysis_id,
                    alignment_layer=cand.alignment_layer,
                    target_ref_id=cand.target_ref_id,
                    target_code=cand.target_code,
                    target_title=cand.target_title,
                    policy_id=cand.policy_id,
                    alignment_classification=cand.alignment_classification,
                    assessment_status=cand.assessment_status,
                    evidence_status=cand.evidence_status,
                    matching_methods_json=cand.matching_methods,
                    matching_rationale=cand.matching_rationale,
                    composite_rank_score=cand.composite_rank_score,
                    source_references_json=cand.source_references,
                    source_type=cand.source_type,
                    validation_status=cand.validation_status,
                    review_status=cand.review_status,
                )
            )
            for dim_name, dim in cand.dimensions.items():
                self.db.add(
                    AlignmentAssessmentRecord(
                        assessment_id=f"AA-{uuid.uuid4().hex[:10].upper()}",
                        candidate_id=cand.candidate_id,
                        dimension=dim_name,
                        value=dim.value,
                        numeric_score=dim.numeric_score,
                        rationale=dim.rationale,
                        supporting_refs_json=dim.supporting_refs,
                        contradicting_refs_json=dim.contradicting_refs,
                        assessment_method=dim.assessment_method,
                        limitations_json=dim.limitations,
                    )
                )

        for gap in gaps:
            self.db.add(
                PolicyGapRecord(
                    gap_id=gap.gap_id,
                    analysis_id=analysis_id,
                    gap_type=gap.gap_type,
                    description=gap.description,
                    related_issue_ids_json=gap.related_issue_ids,
                    related_sdg_targets_json=gap.related_sdg_targets,
                    related_policy_ids_json=gap.related_policy_ids,
                    relevant_provision_ids_json=gap.relevant_provision_ids,
                    evidence_ids_json=gap.evidence_ids,
                    assessment_status=gap.assessment_status,
                    limitations_json=gap.limitations,
                )
            )

        for conf in conflicts:
            self.db.add(
                PolicyConflictRecord(
                    conflict_id=conf.conflict_id,
                    analysis_id=analysis_id,
                    conflict_type=conf.conflict_type,
                    policy_ids_json=conf.policy_ids,
                    provision_ids_json=conf.provision_ids,
                    comparison_rationale=conf.comparison_rationale,
                    supporting_excerpts_json=conf.supporting_excerpts,
                    uncertainty=conf.uncertainty,
                    review_status=conf.review_status,
                )
            )

        self.db.commit()
        return rec

    def get_analysis(self, analysis_id: str) -> AlignmentAnalysisRecord | None:
        return self.db.execute(
            select(AlignmentAnalysisRecord).where(AlignmentAnalysisRecord.analysis_id == analysis_id)
        ).scalar_one_or_none()

    def list_analyses(self, page: int = 1, page_size: int = 20) -> tuple[list[AlignmentAnalysisSummary], int]:
        total = self.db.execute(select(func.count(AlignmentAnalysisRecord.id))).scalar_one()
        rows = self.db.execute(
            select(AlignmentAnalysisRecord)
            .order_by(AlignmentAnalysisRecord.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
        items = [
            AlignmentAnalysisSummary(
                analysis_id=r.analysis_id,
                issue_id=r.issue_id,
                framework_version=r.framework_version,
                country=r.country,
                province=r.province,
                regency=r.regency,
                validation_status=r.validation_status,
                review_status=r.review_status,
                algorithm_version=r.algorithm_version,
                created_at=r.created_at,
            )
            for r in rows
        ]
        return items, total

    def list_candidates(
        self, analysis_id: str, *, layer: str | None = None
    ) -> list[AlignmentCandidateSchema]:
        stmt = select(AlignmentCandidateRecord).where(AlignmentCandidateRecord.analysis_id == analysis_id)
        if layer:
            stmt = stmt.where(AlignmentCandidateRecord.alignment_layer == layer)
        rows = self.db.execute(
            stmt.order_by(AlignmentCandidateRecord.composite_rank_score.desc(), AlignmentCandidateRecord.id.asc())
        ).scalars().all()
        out: list[AlignmentCandidateSchema] = []
        for r in rows:
            dim_rows = self.db.execute(
                select(AlignmentAssessmentRecord).where(AlignmentAssessmentRecord.candidate_id == r.candidate_id)
            ).scalars().all()
            dims = {
                d.dimension: AlignmentDimensionSchema(
                    dimension=d.dimension,
                    value=d.value,  # type: ignore[arg-type]
                    numeric_score=d.numeric_score,
                    rationale=d.rationale,
                    supporting_refs=list(d.supporting_refs_json),
                    contradicting_refs=list(d.contradicting_refs_json),
                    assessment_method=d.assessment_method,
                    limitations=list(d.limitations_json),
                )
                for d in dim_rows
            }
            out.append(
                AlignmentCandidateSchema(
                    candidate_id=r.candidate_id,
                    analysis_id=r.analysis_id,
                    alignment_layer=r.alignment_layer,  # type: ignore[arg-type]
                    target_ref_id=r.target_ref_id,
                    target_code=r.target_code,
                    target_title=r.target_title,
                    policy_id=r.policy_id,
                    alignment_classification=r.alignment_classification,  # type: ignore[arg-type]
                    assessment_status=r.assessment_status,  # type: ignore[arg-type]
                    evidence_status=r.evidence_status,  # type: ignore[arg-type]
                    matching_methods=list(r.matching_methods_json),
                    matching_rationale=r.matching_rationale,
                    composite_rank_score=r.composite_rank_score,
                    dimensions=dims,
                    source_references=list(r.source_references_json),
                    source_type=r.source_type,
                    validation_status=r.validation_status,
                    review_status=r.review_status,
                )
            )
        return out

    def list_gaps(self, analysis_id: str) -> list[PolicyGapSchema]:
        rows = self.db.execute(
            select(PolicyGapRecord).where(PolicyGapRecord.analysis_id == analysis_id)
        ).scalars().all()
        return [
            PolicyGapSchema(
                gap_id=r.gap_id,
                gap_type=r.gap_type,
                description=r.description,
                related_issue_ids=list(r.related_issue_ids_json),
                related_sdg_targets=list(r.related_sdg_targets_json),
                related_policy_ids=list(r.related_policy_ids_json),
                relevant_provision_ids=list(r.relevant_provision_ids_json),
                evidence_ids=list(r.evidence_ids_json),
                assessment_status=r.assessment_status,
                limitations=list(r.limitations_json),
            )
            for r in rows
        ]

    def list_conflicts(self, analysis_id: str) -> list[PolicyConflictSchema]:
        rows = self.db.execute(
            select(PolicyConflictRecord).where(PolicyConflictRecord.analysis_id == analysis_id)
        ).scalars().all()
        return [
            PolicyConflictSchema(
                conflict_id=r.conflict_id,
                conflict_type=r.conflict_type,
                policy_ids=list(r.policy_ids_json),
                provision_ids=list(r.provision_ids_json),
                comparison_rationale=r.comparison_rationale,
                supporting_excerpts=list(r.supporting_excerpts_json),
                uncertainty=r.uncertainty,
                review_status=r.review_status,
            )
            for r in rows
        ]

    def review_candidate(
        self, candidate_id: str, req: AlignmentCandidateReviewRequest
    ) -> ExpertAlignmentReviewSchema | None:
        cand = self.db.execute(
            select(AlignmentCandidateRecord).where(AlignmentCandidateRecord.candidate_id == candidate_id)
        ).scalar_one_or_none()
        if cand is None:
            return None
        prev_status = cand.review_status
        cand.review_status = req.decision
        cand.validation_status = req.validation_status
        rev = ExpertAlignmentReviewRecord(
            review_id=f"EAR-{uuid.uuid4().hex[:10].upper()}",
            candidate_id=candidate_id,
            reviewer_id=req.reviewer_id,
            decision=req.decision,
            previous_status=prev_status,
            new_status=req.decision,
            reviewer_notes=req.reviewer_notes,
            evidence_references_json=req.evidence_references,
        )
        self.db.add(rev)
        self.db.commit()
        self.db.refresh(rev)
        return ExpertAlignmentReviewSchema(
            review_id=rev.review_id,
            candidate_id=rev.candidate_id,
            reviewer_id=rev.reviewer_id,
            decision=rev.decision,
            previous_status=rev.previous_status,
            new_status=rev.new_status,
            reviewer_notes=rev.reviewer_notes,
            evidence_references=list(rev.evidence_references_json),
            created_at=rev.created_at,
        )
