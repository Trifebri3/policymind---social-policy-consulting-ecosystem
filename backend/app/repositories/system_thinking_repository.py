"""SQLAlchemy repository for Sprint 5B System Thinking & Causal Loop Analysis."""

from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    CausalRelationshipRecord,
    DelayAssessmentRecord,
    FeedbackLoopEdgeRecord,
    FeedbackLoopRecord,
    SystemAssumptionRecord,
    SystemModelVersionRecord,
    SystemThinkingAnalysisRecord,
    SystemValidationRecord,
    SystemVariableRecord,
    VariableAliasRecord,
)
from app.schemas.nlp.system_thinking import (
    CausalRelationshipSchema,
    DelayAssessmentSchema,
    FeedbackLoopSchema,
    LoopReviewRequest,
    RelationshipReviewRequest,
    SystemAssumptionSchema,
    SystemModelVersionSchema,
    SystemThinkingAnalysisSummary,
    SystemThinkingReportSchema,
    SystemValidationSchema,
    SystemVariableSchema,
    VariableAliasSchema,
    VariableReviewRequest,
)


class SystemThinkingRepository:
    """Authoritative persistence layer for System Thinking analyses, models, reviews, and versions."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save_analysis_bundle(
        self,
        *,
        analysis_id: str,
        target_issue_id: str | None,
        target_issue_name: str,
        root_cause_analysis_id: str | None,
        geographic_scope: str | None,
        temporal_scope: str | None,
        domain_filters: list[str],
        algorithm_version: str,
        configuration_snapshot: dict[str, Any],
        provenance: dict[str, Any],
        created_by: str,
        variables: list[SystemVariableSchema],
        relationships: list[CausalRelationshipSchema],
        loops: list[FeedbackLoopSchema],
        assumptions: list[SystemAssumptionSchema],
        report: SystemThinkingReportSchema,
    ) -> SystemThinkingAnalysisRecord:
        record = SystemThinkingAnalysisRecord(
            analysis_id=analysis_id,
            target_issue_id=target_issue_id,
            target_issue_name=target_issue_name,
            root_cause_analysis_id=root_cause_analysis_id,
            geographic_scope=geographic_scope,
            temporal_scope=temporal_scope,
            domain_filters_json=domain_filters,
            version_number=1,
            analysis_status="completed",
            source_type="extracted",
            validation_status="draft",
            review_status="pending_review",
            algorithm_version=algorithm_version,
            configuration_snapshot_json=configuration_snapshot,
            provenance_json=provenance,
            report_json=report.model_dump(mode="json"),
            created_by=created_by,
        )
        self.db.add(record)

        for var in variables:
            self.db.add(
                SystemVariableRecord(
                    variable_id=var.variable_id,
                    analysis_id=analysis_id,
                    version_number=var.version_number,
                    canonical_name=var.canonical_name,
                    display_name=var.display_name,
                    description=var.description,
                    variable_type=var.variable_type,
                    domain=var.domain,
                    unit=var.unit,
                    geographic_scope=var.geographic_scope,
                    temporal_scope=var.temporal_scope,
                    source_claim_ids_json=var.source_claim_ids,
                    source_evidence_ids_json=var.source_evidence_ids,
                    source_node_ids_json=var.source_node_ids,
                    extraction_method=var.extraction_method,
                    source_type=var.source_type,
                    validation_status=var.validation_status,
                    review_status=var.review_status,
                    provenance_json={"source_node_ids": var.source_node_ids},
                )
            )
            for alias in var.aliases:
                self.db.add(
                    VariableAliasRecord(
                        alias_id=alias.alias_id,
                        variable_id=var.variable_id,
                        analysis_id=analysis_id,
                        alias_text=alias.alias_text,
                        matching_method=alias.matching_method,
                        similarity_score=alias.similarity_score,
                        approved_by=alias.approved_by,
                    )
                )

        for rel in relationships:
            self.db.add(
                CausalRelationshipRecord(
                    relationship_id=rel.relationship_id,
                    analysis_id=analysis_id,
                    version_number=rel.version_number,
                    source_variable_id=rel.source_variable_id,
                    target_variable_id=rel.target_variable_id,
                    relationship_type=rel.relationship_type,
                    polarity=rel.polarity,
                    polarity_rationale=rel.polarity_rationale,
                    mechanism_description=rel.mechanism_description,
                    claim_ids_json=rel.claim_ids,
                    evidence_ids_json=rel.evidence_ids,
                    contradicting_evidence_ids_json=rel.contradicting_evidence_ids,
                    source_document_ids_json=rel.source_document_ids,
                    source_spans_json=rel.source_spans,
                    assumptions_json=rel.assumptions,
                    extraction_method=rel.extraction_method,
                    algorithm_version=rel.algorithm_version,
                    source_type=rel.source_type,
                    validation_status=rel.validation_status,
                    review_status=rel.review_status,
                )
            )
            self.db.add(
                DelayAssessmentRecord(
                    delay_id=rel.delay.delay_id,
                    analysis_id=analysis_id,
                    relationship_id=rel.relationship_id,
                    delay_status=rel.delay.delay_status,
                    delay_value=rel.delay.delay_value,
                    delay_unit=rel.delay.delay_unit,
                    delay_source_id=rel.delay.delay_source_id,
                    delay_rationale=rel.delay.delay_rationale,
                    validation_status=rel.delay.validation_status,
                )
            )

        for lp in loops:
            self.db.add(
                FeedbackLoopRecord(
                    loop_id=lp.loop_id,
                    analysis_id=analysis_id,
                    version_number=lp.version_number,
                    name=lp.name,
                    loop_type=lp.loop_type,
                    negative_edge_count=lp.negative_edge_count,
                    has_unknown_polarity=lp.has_unknown_polarity,
                    has_association_only=lp.has_association_only,
                    variable_ids_json=lp.variable_ids,
                    relationship_ids_json=lp.relationship_ids,
                    evidence_ids_json=lp.evidence_ids,
                    evidence_coverage=lp.evidence_coverage,
                    explanation=lp.explanation,
                    validation_status=lp.validation_status,
                    review_status=lp.review_status,
                )
            )
            for idx, rel_id in enumerate(lp.relationship_ids):
                self.db.add(
                    FeedbackLoopEdgeRecord(
                        loop_edge_id=f"FLE-{uuid.uuid4().hex[:10].upper()}",
                        loop_id=lp.loop_id,
                        relationship_id=rel_id,
                        step_order=idx,
                    )
                )

        for asm in assumptions:
            self.db.add(
                SystemAssumptionRecord(
                    assumption_id=asm.assumption_id,
                    analysis_id=analysis_id,
                    category=asm.category,
                    description=asm.description,
                    affected_ids_json=asm.affected_ids,
                )
            )

        self.db.add(
            SystemModelVersionRecord(
                version_id=f"SMV-{uuid.uuid4().hex[:10].upper()}",
                analysis_id=analysis_id,
                version_number=1,
                change_summary="Initial automated System Thinking model extraction.",
                created_by=created_by,
                snapshot_json=report.model_dump(mode="json"),
            )
        )
        self.db.commit()
        return record

    def get_analysis(self, analysis_id: str) -> SystemThinkingAnalysisRecord | None:
        return self.db.execute(
            select(SystemThinkingAnalysisRecord).where(
                SystemThinkingAnalysisRecord.analysis_id == analysis_id
            )
        ).scalar_one_or_none()

    def list_analyses(self, page: int = 1, page_size: int = 20) -> tuple[list[SystemThinkingAnalysisSummary], int]:
        total = self.db.execute(select(func.count(SystemThinkingAnalysisRecord.id))).scalar_one()
        rows = self.db.execute(
            select(SystemThinkingAnalysisRecord)
            .order_by(SystemThinkingAnalysisRecord.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
        items = [
            SystemThinkingAnalysisSummary(
                analysis_id=r.analysis_id,
                target_issue_id=r.target_issue_id,
                target_issue_name=r.target_issue_name,
                version_number=r.version_number,
                analysis_status=r.analysis_status,
                validation_status=r.validation_status,
                review_status=r.review_status,
                algorithm_version=r.algorithm_version,
                created_at=r.created_at,
            )
            for r in rows
        ]
        return items, total

    def _to_variable_schema(self, r: SystemVariableRecord) -> SystemVariableSchema:
        aliases = self.db.execute(
            select(VariableAliasRecord).where(VariableAliasRecord.variable_id == r.variable_id)
        ).scalars().all()
        return SystemVariableSchema(
            variable_id=r.variable_id,
            analysis_id=r.analysis_id,
            version_number=r.version_number,
            canonical_name=r.canonical_name,
            display_name=r.display_name,
            description=r.description,
            variable_type=r.variable_type,  # type: ignore[arg-type]
            domain=r.domain,
            unit=r.unit,
            geographic_scope=r.geographic_scope,
            temporal_scope=r.temporal_scope,
            source_claim_ids=list(r.source_claim_ids_json),
            source_evidence_ids=list(r.source_evidence_ids_json),
            source_node_ids=list(r.source_node_ids_json),
            aliases=[
                VariableAliasSchema(
                    alias_id=a.alias_id,
                    variable_id=a.variable_id,
                    alias_text=a.alias_text,
                    matching_method=a.matching_method,
                    similarity_score=a.similarity_score,
                    approved_by=a.approved_by,
                )
                for a in aliases
            ],
            extraction_method=r.extraction_method,
            source_type=r.source_type,
            validation_status=r.validation_status,  # type: ignore[arg-type]
            review_status=r.review_status,
        )

    def list_variables(
        self, analysis_id: str, page: int = 1, page_size: int = 50
    ) -> tuple[list[SystemVariableSchema], int]:
        total = self.db.execute(
            select(func.count(SystemVariableRecord.id)).where(SystemVariableRecord.analysis_id == analysis_id)
        ).scalar_one()
        rows = self.db.execute(
            select(SystemVariableRecord)
            .where(SystemVariableRecord.analysis_id == analysis_id)
            .order_by(SystemVariableRecord.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
        return [self._to_variable_schema(r) for r in rows], total

    def _to_relationship_schema(self, r: CausalRelationshipRecord) -> CausalRelationshipSchema:
        d = self.db.execute(
            select(DelayAssessmentRecord).where(DelayAssessmentRecord.relationship_id == r.relationship_id)
        ).scalar_one_or_none()
        delay = (
            DelayAssessmentSchema(
                delay_id=d.delay_id,
                relationship_id=d.relationship_id,
                delay_status=d.delay_status,  # type: ignore[arg-type]
                delay_value=d.delay_value,
                delay_unit=d.delay_unit,  # type: ignore[arg-type]
                delay_source_id=d.delay_source_id,
                delay_rationale=d.delay_rationale,
                validation_status=d.validation_status,  # type: ignore[arg-type]
            )
            if d
            else DelayAssessmentSchema(
                delay_id=f"DLY-{r.relationship_id}",
                relationship_id=r.relationship_id,
                delay_status="unknown",
                delay_rationale="No delay metadata recorded.",
            )
        )
        return CausalRelationshipSchema(
            relationship_id=r.relationship_id,
            analysis_id=r.analysis_id,
            version_number=r.version_number,
            source_variable_id=r.source_variable_id,
            target_variable_id=r.target_variable_id,
            relationship_type=r.relationship_type,  # type: ignore[arg-type]
            polarity=r.polarity,  # type: ignore[arg-type]
            polarity_rationale=r.polarity_rationale,
            mechanism_description=r.mechanism_description,
            delay=delay,
            claim_ids=list(r.claim_ids_json),
            evidence_ids=list(r.evidence_ids_json),
            contradicting_evidence_ids=list(r.contradicting_evidence_ids_json),
            source_document_ids=list(r.source_document_ids_json),
            source_spans=list(r.source_spans_json),
            assumptions=list(r.assumptions_json),
            extraction_method=r.extraction_method,
            algorithm_version=r.algorithm_version,
            source_type=r.source_type,
            validation_status=r.validation_status,  # type: ignore[arg-type]
            review_status=r.review_status,
        )

    def list_relationships(
        self, analysis_id: str, page: int = 1, page_size: int = 50
    ) -> tuple[list[CausalRelationshipSchema], int]:
        total = self.db.execute(
            select(func.count(CausalRelationshipRecord.id)).where(
                CausalRelationshipRecord.analysis_id == analysis_id
            )
        ).scalar_one()
        rows = self.db.execute(
            select(CausalRelationshipRecord)
            .where(CausalRelationshipRecord.analysis_id == analysis_id)
            .order_by(CausalRelationshipRecord.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
        return [self._to_relationship_schema(r) for r in rows], total

    def list_loops(
        self, analysis_id: str, page: int = 1, page_size: int = 50
    ) -> tuple[list[FeedbackLoopSchema], int]:
        total = self.db.execute(
            select(func.count(FeedbackLoopRecord.id)).where(FeedbackLoopRecord.analysis_id == analysis_id)
        ).scalar_one()
        rows = self.db.execute(
            select(FeedbackLoopRecord)
            .where(FeedbackLoopRecord.analysis_id == analysis_id)
            .order_by(FeedbackLoopRecord.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
        items = [
            FeedbackLoopSchema(
                loop_id=r.loop_id,
                analysis_id=r.analysis_id,
                version_number=r.version_number,
                name=r.name,
                loop_type=r.loop_type,  # type: ignore[arg-type]
                variable_ids=list(r.variable_ids_json),
                relationship_ids=list(r.relationship_ids_json),
                negative_edge_count=r.negative_edge_count,
                has_unknown_polarity=r.has_unknown_polarity,
                has_association_only=r.has_association_only,
                evidence_ids=list(r.evidence_ids_json),
                evidence_coverage=r.evidence_coverage,  # type: ignore[arg-type]
                explanation=r.explanation,
                validation_status=r.validation_status,  # type: ignore[arg-type]
                review_status=r.review_status,
            )
            for r in rows
        ]
        return items, total

    def replace_detected_loops(self, analysis_id: str, loops: list[FeedbackLoopSchema]) -> None:
        existing = self.db.execute(
            select(FeedbackLoopRecord).where(
                FeedbackLoopRecord.analysis_id == analysis_id,
                FeedbackLoopRecord.validation_status == "draft",
            )
        ).scalars().all()
        for row in existing:
            self.db.delete(row)
        self.db.flush()

        for lp in loops:
            self.db.add(
                FeedbackLoopRecord(
                    loop_id=lp.loop_id,
                    analysis_id=analysis_id,
                    version_number=lp.version_number,
                    name=lp.name,
                    loop_type=lp.loop_type,
                    negative_edge_count=lp.negative_edge_count,
                    has_unknown_polarity=lp.has_unknown_polarity,
                    has_association_only=lp.has_association_only,
                    variable_ids_json=lp.variable_ids,
                    relationship_ids_json=lp.relationship_ids,
                    evidence_ids_json=lp.evidence_ids,
                    evidence_coverage=lp.evidence_coverage,
                    explanation=lp.explanation,
                    validation_status=lp.validation_status,
                    review_status=lp.review_status,
                )
            )
            for idx, rel_id in enumerate(lp.relationship_ids):
                self.db.add(
                    FeedbackLoopEdgeRecord(
                        loop_edge_id=f"FLE-{uuid.uuid4().hex[:10].upper()}",
                        loop_id=lp.loop_id,
                        relationship_id=rel_id,
                        step_order=idx,
                    )
                )
        self.db.commit()

    def review_variable(self, variable_id: str, req: VariableReviewRequest) -> SystemValidationSchema | None:
        rec = self.db.execute(
            select(SystemVariableRecord).where(SystemVariableRecord.variable_id == variable_id)
        ).scalar_one_or_none()
        if rec is None:
            return None
        prev = {
            "validation_status": rec.validation_status,
            "display_name": rec.display_name,
            "description": rec.description,
            "variable_type": rec.variable_type,
        }
        rec.validation_status = req.decision
        rec.review_status = req.decision
        if req.display_name is not None:
            rec.display_name = req.display_name
        if req.description is not None:
            rec.description = req.description
        if req.variable_type is not None:
            rec.variable_type = req.variable_type
        new_state = {
            "validation_status": rec.validation_status,
            "display_name": rec.display_name,
            "description": rec.description,
            "variable_type": rec.variable_type,
        }
        val = SystemValidationRecord(
            validation_id=f"SVAL-{uuid.uuid4().hex[:10].upper()}",
            analysis_id=rec.analysis_id,
            target_type="variable",
            target_id=variable_id,
            version_number=rec.version_number,
            reviewer_id=req.reviewer_id,
            decision=req.decision,
            previous_state_json=prev,
            new_state_json=new_state,
            reviewer_notes=req.reviewer_notes,
        )
        self.db.add(val)
        self.db.commit()
        self.db.refresh(val)
        return SystemValidationSchema(
            validation_id=val.validation_id,
            analysis_id=val.analysis_id,
            target_type=val.target_type,
            target_id=val.target_id,
            version_number=val.version_number,
            reviewer_id=val.reviewer_id,
            decision=val.decision,
            previous_state=prev,
            new_state=new_state,
            reviewer_notes=val.reviewer_notes,
            created_at=val.created_at,
        )

    def review_relationship(
        self, relationship_id: str, req: RelationshipReviewRequest
    ) -> SystemValidationSchema | None:
        rec = self.db.execute(
            select(CausalRelationshipRecord).where(CausalRelationshipRecord.relationship_id == relationship_id)
        ).scalar_one_or_none()
        if rec is None:
            return None
        prev = {
            "validation_status": rec.validation_status,
            "polarity": rec.polarity,
            "relationship_type": rec.relationship_type,
            "mechanism_description": rec.mechanism_description,
        }
        rec.validation_status = req.decision
        rec.review_status = req.decision
        if req.polarity is not None:
            rec.polarity = req.polarity
        if req.relationship_type is not None:
            rec.relationship_type = req.relationship_type
        if req.mechanism_description is not None:
            rec.mechanism_description = req.mechanism_description

        delay_rec = self.db.execute(
            select(DelayAssessmentRecord).where(DelayAssessmentRecord.relationship_id == relationship_id)
        ).scalar_one_or_none()
        if delay_rec and any(
            v is not None for v in (req.delay_status, req.delay_value, req.delay_unit, req.delay_rationale)
        ):
            if req.delay_status is not None:
                delay_rec.delay_status = req.delay_status
            if req.delay_value is not None:
                delay_rec.delay_value = req.delay_value
            if req.delay_unit is not None:
                delay_rec.delay_unit = req.delay_unit
            if req.delay_rationale is not None:
                delay_rec.delay_rationale = req.delay_rationale
            delay_rec.validation_status = req.decision

        new_state = {
            "validation_status": rec.validation_status,
            "polarity": rec.polarity,
            "relationship_type": rec.relationship_type,
            "mechanism_description": rec.mechanism_description,
        }
        val = SystemValidationRecord(
            validation_id=f"SVAL-{uuid.uuid4().hex[:10].upper()}",
            analysis_id=rec.analysis_id,
            target_type="relationship",
            target_id=relationship_id,
            version_number=rec.version_number,
            reviewer_id=req.reviewer_id,
            decision=req.decision,
            previous_state_json=prev,
            new_state_json=new_state,
            reviewer_notes=req.reviewer_notes,
        )
        self.db.add(val)
        self.db.commit()
        self.db.refresh(val)
        return SystemValidationSchema(
            validation_id=val.validation_id,
            analysis_id=val.analysis_id,
            target_type=val.target_type,
            target_id=val.target_id,
            version_number=val.version_number,
            reviewer_id=val.reviewer_id,
            decision=val.decision,
            previous_state=prev,
            new_state=new_state,
            reviewer_notes=val.reviewer_notes,
            created_at=val.created_at,
        )

    def review_loop(self, loop_id: str, req: LoopReviewRequest) -> SystemValidationSchema | None:
        rec = self.db.execute(
            select(FeedbackLoopRecord).where(FeedbackLoopRecord.loop_id == loop_id)
        ).scalar_one_or_none()
        if rec is None:
            return None
        prev = {
            "validation_status": rec.validation_status,
            "name": rec.name,
            "loop_type": rec.loop_type,
        }
        rec.validation_status = req.decision
        rec.review_status = req.decision
        if req.name is not None:
            rec.name = req.name
        if req.loop_type is not None:
            rec.loop_type = req.loop_type
        new_state = {
            "validation_status": rec.validation_status,
            "name": rec.name,
            "loop_type": rec.loop_type,
        }
        val = SystemValidationRecord(
            validation_id=f"SVAL-{uuid.uuid4().hex[:10].upper()}",
            analysis_id=rec.analysis_id,
            target_type="loop",
            target_id=loop_id,
            version_number=rec.version_number,
            reviewer_id=req.reviewer_id,
            decision=req.decision,
            previous_state_json=prev,
            new_state_json=new_state,
            reviewer_notes=req.reviewer_notes,
        )
        self.db.add(val)
        self.db.commit()
        self.db.refresh(val)
        return SystemValidationSchema(
            validation_id=val.validation_id,
            analysis_id=val.analysis_id,
            target_type=val.target_type,
            target_id=val.target_id,
            version_number=val.version_number,
            reviewer_id=val.reviewer_id,
            decision=val.decision,
            previous_state=prev,
            new_state=new_state,
            reviewer_notes=val.reviewer_notes,
            created_at=val.created_at,
        )

    def create_model_version(
        self, analysis_id: str, created_by: str, change_summary: str
    ) -> SystemModelVersionSchema | None:
        analysis = self.get_analysis(analysis_id)
        if analysis is None:
            return None
        new_ver = analysis.version_number + 1
        analysis.version_number = new_ver

        vars_list, _ = self.list_variables(analysis_id, page=1, page_size=1000)
        rels_list, _ = self.list_relationships(analysis_id, page=1, page_size=1000)
        loops_list, _ = self.list_loops(analysis_id, page=1, page_size=1000)

        snapshot = {
            "version_number": new_ver,
            "variables": [v.model_dump(mode="json") for v in vars_list],
            "relationships": [r.model_dump(mode="json") for r in rels_list],
            "loops": [lp.model_dump(mode="json") for lp in loops_list],
        }
        ver_rec = SystemModelVersionRecord(
            version_id=f"SMV-{uuid.uuid4().hex[:10].upper()}",
            analysis_id=analysis_id,
            version_number=new_ver,
            change_summary=change_summary,
            created_by=created_by,
            snapshot_json=snapshot,
        )
        self.db.add(ver_rec)
        self.db.commit()
        self.db.refresh(ver_rec)
        return SystemModelVersionSchema(
            version_id=ver_rec.version_id,
            analysis_id=ver_rec.analysis_id,
            version_number=ver_rec.version_number,
            change_summary=ver_rec.change_summary,
            created_by=ver_rec.created_by,
            created_at=ver_rec.created_at,
        )
