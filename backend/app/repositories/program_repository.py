"""SQLAlchemy repository for Sprint 7A Program Registry & Program Matching."""

from typing import Any
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.models import (
    ProgramCoverageGapRecord,
    ProgramDuplicateCandidateRecord,
    ProgramMatchAnalysisRecord,
    ProgramMatchAssessmentRecord,
    ProgramMatchCandidateRecord,
    ProgramOverlapRecord,
    ProgramRecord,
    ProgramReviewRecord,
)
from app.schemas.nlp.programs import (
    ProgramCoverageGapSchema,
    ProgramDuplicateCandidateSchema,
    ProgramIntelligenceReportSchema,
    ProgramMatchAnalysisSummary,
    ProgramMatchCandidateSchema,
    ProgramMatchDimensionSchema,
    ProgramOverlapSchema,
    ProgramReviewRequest,
    ProgramReviewSchema,
    ProgramSchema,
    ProgramUpdateRequest,
)


class ProgramRepository:
    """Authoritative persistence layer for Program Registry, duplicate candidates, matches, and reviews."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_program(self, program_id: str) -> ProgramRecord | None:
        return self.db.execute(
            select(ProgramRecord).where(ProgramRecord.program_id == program_id)
        ).scalar_one_or_none()

    def get_by_program_code(self, program_code: str) -> ProgramRecord | None:
        return self.db.execute(
            select(ProgramRecord).where(ProgramRecord.program_code == program_code)
        ).scalar_one_or_none()

    def list_programs(
        self,
        *,
        program_type: str | None = None,
        program_status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ProgramRecord], int]:
        stmt = select(ProgramRecord)
        cnt_stmt = select(func.count(ProgramRecord.id))
        if program_type:
            stmt = stmt.where(ProgramRecord.program_type == program_type)
            cnt_stmt = cnt_stmt.where(ProgramRecord.program_type == program_type)
        if program_status:
            stmt = stmt.where(ProgramRecord.program_status == program_status)
            cnt_stmt = cnt_stmt.where(ProgramRecord.program_status == program_status)
        total = self.db.execute(cnt_stmt).scalar_one()
        rows = self.db.execute(
            stmt.order_by(ProgramRecord.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
        return list(rows), total

    def to_schema(self, r: ProgramRecord) -> ProgramSchema:
        dup_rows = self.db.execute(
            select(ProgramDuplicateCandidateRecord).where(
                or_(
                    ProgramDuplicateCandidateRecord.program_a_id == r.program_id,
                    ProgramDuplicateCandidateRecord.program_b_id == r.program_id,
                )
            )
        ).scalars().all()
        return ProgramSchema(
            program_id=r.program_id,
            program_code=r.program_code,
            name=r.name,
            normalized_name=r.normalized_name,
            description=r.description,
            program_type=r.program_type,
            categories=list(r.categories_json),
            domains=list(r.domains_json),
            implementing_organizations=list(r.implementing_orgs_json),
            funding_organizations=list(r.funding_orgs_json),
            objectives=list(r.objectives_json),
            activities=list(r.activities_json),
            planned_outputs=list(r.planned_outputs_json),
            intended_outcomes=list(r.intended_outcomes_json),
            target_population=list(r.target_population_json),
            locations=list(r.locations_json),
            start_date=r.start_date,
            end_date=r.end_date,
            program_status=r.program_status,  # type: ignore[arg-type]
            budget=r.budget,
            currency=r.currency,
            capacity=r.capacity,
            resource_requirements=list(r.resource_requirements_json),
            issue_ids=list(r.issue_ids_json),
            cause_ids=list(r.cause_ids_json),
            intervention_ids=list(r.intervention_ids_json),
            sdg_target_ids=list(r.sdg_target_ids_json),
            policy_ids=list(r.policy_ids_json),
            evidence_ids=list(r.evidence_ids_json),
            source_type=r.source_type,
            validation_status=r.validation_status,
            review_status=r.review_status,
            provenance=dict(r.provenance_json),
            duplicate_candidates=[
                ProgramDuplicateCandidateSchema(
                    duplicate_id=d.duplicate_id,
                    program_a_id=d.program_a_id,
                    program_b_id=d.program_b_id,
                    similarity_score=d.similarity_score,
                    match_reason=d.match_reason,
                    review_status=d.review_status,
                )
                for d in dup_rows
            ],
            created_at=r.created_at,
        )

    def update_program(self, program_id: str, req: ProgramUpdateRequest) -> ProgramSchema | None:
        rec = self.get_program(program_id)
        if rec is None:
            return None
        if req.name is not None:
            rec.name = req.name.strip()
        if req.description is not None:
            rec.description = req.description
        if req.program_status is not None:
            rec.program_status = req.program_status
        if req.locations is not None:
            rec.locations_json = req.locations
        if req.target_population is not None:
            rec.target_population_json = req.target_population
        if req.activities is not None:
            rec.activities_json = req.activities
        if req.budget is not None:
            rec.budget = req.budget
        if req.capacity is not None:
            rec.capacity = req.capacity
        self.db.commit()
        self.db.refresh(rec)
        return self.to_schema(rec)

    def review_program(self, program_id: str, req: ProgramReviewRequest) -> ProgramReviewSchema | None:
        rec = self.get_program(program_id)
        if rec is None:
            return None
        prev = rec.review_status
        rec.review_status = req.decision
        rec.validation_status = req.validation_status
        rev = ProgramReviewRecord(
            review_id=f"PREV-{uuid.uuid4().hex[:10].upper()}",
            target_type="program",
            target_id=program_id,
            reviewer_id=req.reviewer_id,
            decision=req.decision,
            previous_status=prev,
            new_status=req.decision,
            reviewer_notes=req.reviewer_notes,
        )
        self.db.add(rev)
        self.db.commit()
        self.db.refresh(rev)
        return ProgramReviewSchema(
            review_id=rev.review_id,
            target_type=rev.target_type,
            target_id=rev.target_id,
            reviewer_id=rev.reviewer_id,
            decision=rev.decision,
            previous_status=rev.previous_status,
            new_status=rev.new_status,
            reviewer_notes=rev.reviewer_notes,
            created_at=rev.created_at,
        )

    def save_match_bundle(
        self,
        *,
        analysis_id: str,
        issue_id: str | None,
        root_cause_analysis_id: str | None,
        intervention_analysis_id: str | None,
        algorithm_version: str,
        configuration_snapshot: dict[str, Any],
        created_by: str,
        matches: list[ProgramMatchCandidateSchema],
        gaps: list[ProgramCoverageGapSchema],
        overlaps: list[ProgramOverlapSchema],
        report: ProgramIntelligenceReportSchema,
    ) -> ProgramMatchAnalysisRecord:
        rec = ProgramMatchAnalysisRecord(
            analysis_id=analysis_id,
            issue_id=issue_id,
            root_cause_analysis_id=root_cause_analysis_id,
            intervention_analysis_id=intervention_analysis_id,
            algorithm_version=algorithm_version,
            configuration_snapshot_json=configuration_snapshot,
            report_json=report.model_dump(mode="json"),
            created_by=created_by,
        )
        self.db.add(rec)

        for m in matches:
            self.db.add(
                ProgramMatchCandidateRecord(
                    candidate_id=m.candidate_id,
                    analysis_id=analysis_id,
                    program_id=m.program_id,
                    program_name=m.program_name,
                    matching_methods_json=m.matching_methods,
                    explanation=m.explanation,
                    composite_score=m.composite_score,
                    assessment_status=m.assessment_status,
                    validation_status=m.validation_status,
                    review_status=m.review_status,
                )
            )
            for dim_name, dim in m.dimensions.items():
                self.db.add(
                    ProgramMatchAssessmentRecord(
                        assessment_id=f"PMA-{uuid.uuid4().hex[:10].upper()}",
                        candidate_id=m.candidate_id,
                        dimension=dim_name,
                        status=dim.status,
                        result=dim.result,
                        rationale=dim.rationale,
                        evidence_refs_json=dim.evidence_refs,
                        missing_information_json=dim.missing_information,
                        assessment_method=dim.assessment_method,
                    )
                )

        for g in gaps:
            self.db.add(
                ProgramCoverageGapRecord(
                    gap_id=g.gap_id,
                    analysis_id=analysis_id,
                    coverage_level=g.coverage_level,
                    target_entity=g.target_entity,
                    coverage_status=g.coverage_status,
                    relevant_program_ids_json=g.relevant_program_ids,
                    missing_information_json=g.missing_information,
                    search_scope_note=g.search_scope_note,
                )
            )

        for ov in overlaps:
            self.db.add(
                ProgramOverlapRecord(
                    overlap_id=ov.overlap_id,
                    analysis_id=analysis_id,
                    program_a_id=ov.program_a_id,
                    program_b_id=ov.program_b_id,
                    relationship_type=ov.relationship_type,
                    rationale=ov.rationale,
                    evidence_ids_json=ov.evidence_ids,
                    assumptions_json=ov.assumptions,
                    validation_status=ov.validation_status,
                )
            )

        self.db.commit()
        return rec

    def get_match_analysis(self, analysis_id: str) -> ProgramMatchAnalysisRecord | None:
        return self.db.execute(
            select(ProgramMatchAnalysisRecord).where(ProgramMatchAnalysisRecord.analysis_id == analysis_id)
        ).scalar_one_or_none()

    def list_match_analyses(
        self, page: int = 1, page_size: int = 20
    ) -> tuple[list[ProgramMatchAnalysisSummary], int]:
        total = self.db.execute(select(func.count(ProgramMatchAnalysisRecord.id))).scalar_one()
        rows = self.db.execute(
            select(ProgramMatchAnalysisRecord)
            .order_by(ProgramMatchAnalysisRecord.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
        items = [
            ProgramMatchAnalysisSummary(
                analysis_id=r.analysis_id,
                issue_id=r.issue_id,
                algorithm_version=r.algorithm_version,
                created_at=r.created_at,
            )
            for r in rows
        ]
        return items, total

    def list_match_candidates(self, analysis_id: str) -> list[ProgramMatchCandidateSchema]:
        rows = self.db.execute(
            select(ProgramMatchCandidateRecord)
            .where(ProgramMatchCandidateRecord.analysis_id == analysis_id)
            .order_by(ProgramMatchCandidateRecord.id.asc())
        ).scalars().all()
        out: list[ProgramMatchCandidateSchema] = []
        for r in rows:
            dims = {
                d.dimension: ProgramMatchDimensionSchema(
                    dimension=d.dimension,
                    status=d.status,  # type: ignore[arg-type]
                    result=d.result,  # type: ignore[arg-type]
                    rationale=d.rationale,
                    evidence_refs=list(d.evidence_refs_json),
                    missing_information=list(d.missing_information_json),
                    assessment_method=d.assessment_method,
                )
                for d in self.db.execute(
                    select(ProgramMatchAssessmentRecord).where(
                        ProgramMatchAssessmentRecord.candidate_id == r.candidate_id
                    )
                )
                .scalars()
                .all()
            }
            out.append(
                ProgramMatchCandidateSchema(
                    candidate_id=r.candidate_id,
                    analysis_id=r.analysis_id,
                    program_id=r.program_id,
                    program_name=r.program_name,
                    matching_methods=list(r.matching_methods_json),
                    dimensions=dims,
                    explanation=r.explanation,
                    composite_score=r.composite_score,
                    assessment_status=r.assessment_status,
                    validation_status=r.validation_status,
                    review_status=r.review_status,
                )
            )
        return out

    def list_coverage_gaps(self, analysis_id: str) -> list[ProgramCoverageGapSchema]:
        rows = self.db.execute(
            select(ProgramCoverageGapRecord).where(ProgramCoverageGapRecord.analysis_id == analysis_id)
        ).scalars().all()
        return [
            ProgramCoverageGapSchema(
                gap_id=r.gap_id,
                coverage_level=r.coverage_level,
                target_entity=r.target_entity,
                coverage_status=r.coverage_status,  # type: ignore[arg-type]
                relevant_program_ids=list(r.relevant_program_ids_json),
                missing_information=list(r.missing_information_json),
                search_scope_note=r.search_scope_note,
            )
            for r in rows
        ]

    def list_overlaps(self, analysis_id: str) -> list[ProgramOverlapSchema]:
        rows = self.db.execute(
            select(ProgramOverlapRecord).where(ProgramOverlapRecord.analysis_id == analysis_id)
        ).scalars().all()
        return [
            ProgramOverlapSchema(
                overlap_id=r.overlap_id,
                program_a_id=r.program_a_id,
                program_b_id=r.program_b_id,
                relationship_type=r.relationship_type,  # type: ignore[arg-type]
                rationale=r.rationale,
                evidence_ids=list(r.evidence_ids_json),
                assumptions=list(r.assumptions_json),
                validation_status=r.validation_status,
            )
            for r in rows
        ]

    def review_match_candidate(
        self, candidate_id: str, req: ProgramReviewRequest
    ) -> ProgramReviewSchema | None:
        cand = self.db.execute(
            select(ProgramMatchCandidateRecord).where(ProgramMatchCandidateRecord.candidate_id == candidate_id)
        ).scalar_one_or_none()
        if cand is None:
            return None
        prev = cand.review_status
        cand.review_status = req.decision
        cand.validation_status = req.validation_status
        rev = ProgramReviewRecord(
            review_id=f"PREV-{uuid.uuid4().hex[:10].upper()}",
            target_type="match_candidate",
            target_id=candidate_id,
            reviewer_id=req.reviewer_id,
            decision=req.decision,
            previous_status=prev,
            new_status=req.decision,
            reviewer_notes=req.reviewer_notes,
        )
        self.db.add(rev)
        self.db.commit()
        self.db.refresh(rev)
        return ProgramReviewSchema(
            review_id=rev.review_id,
            target_type=rev.target_type,
            target_id=rev.target_id,
            reviewer_id=rev.reviewer_id,
            decision=rev.decision,
            previous_status=rev.previous_status,
            new_status=rev.new_status,
            reviewer_notes=rev.reviewer_notes,
            created_at=rev.created_at,
        )
