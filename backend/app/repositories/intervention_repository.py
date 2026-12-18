"""SQLAlchemy repository for Sprint 6B Intervention Design & Strategy Generation."""

from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    FeasibilityAssessmentRecord,
    InterventionAnalysisRecord,
    InterventionCandidateRecord,
    InterventionComparisonRecord,
    InterventionDependencyRecord,
    InterventionPointRecord,
    InterventionReviewRecord,
    InterventionRiskRecord,
    MonitoringIndicatorRecord,
    TheoryOfChangeRecord,
)
from app.schemas.nlp.interventions import (
    DependencySchema,
    FeasibilityAssessmentItem,
    InterventionAnalysisSummary,
    InterventionCandidateSchema,
    InterventionPointSchema,
    InterventionReportSchema,
    InterventionReviewRequest,
    InterventionReviewSchema,
    MonitoringIndicatorSchema,
    ResourceRequirementSchema,
    RiskItemSchema,
    TheoryOfChangeLinkSchema,
    TheoryOfChangeNodeSchema,
    TheoryOfChangeSchema,
)


class InterventionRepository:
    """Authoritative persistence layer for Sprint 6B intervention designs, assessments, ToC, and reviews."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save_analysis_bundle(
        self,
        *,
        analysis_id: str,
        issue_id: str | None,
        root_cause_analysis_id: str | None,
        system_thinking_analysis_id: str | None,
        alignment_analysis_id: str | None,
        algorithm_version: str,
        configuration_snapshot: dict[str, Any],
        provenance: dict[str, Any],
        created_by: str,
        points: list[InterventionPointSchema],
        candidates: list[InterventionCandidateSchema],
        dependencies: list[DependencySchema],
        report: InterventionReportSchema,
    ) -> InterventionAnalysisRecord:
        rec = InterventionAnalysisRecord(
            analysis_id=analysis_id,
            issue_id=issue_id,
            root_cause_analysis_id=root_cause_analysis_id,
            system_thinking_analysis_id=system_thinking_analysis_id,
            alignment_analysis_id=alignment_analysis_id,
            version_number=1,
            source_type="extracted",
            validation_status="unvalidated",
            review_status="pending",
            algorithm_version=algorithm_version,
            configuration_snapshot_json=configuration_snapshot,
            provenance_json=provenance,
            report_json=report.model_dump(mode="json"),
            created_by=created_by,
        )
        self.db.add(rec)

        for pt in points:
            self.db.add(
                InterventionPointRecord(
                    intervention_point_id=pt.intervention_point_id,
                    analysis_id=analysis_id,
                    name=pt.name,
                    category=pt.category,
                    description=pt.description,
                    related_issue_ids_json=pt.related_issue_ids,
                    related_cause_ids_json=pt.related_cause_ids,
                    related_variable_ids_json=pt.related_variable_ids,
                    related_relationship_ids_json=pt.related_relationship_ids,
                    related_loop_ids_json=pt.related_loop_ids,
                    supporting_evidence_ids_json=pt.supporting_evidence_ids,
                    policy_alignment_ids_json=pt.policy_alignment_ids,
                    dimensions_json=pt.dimensions,
                    assumptions_json=pt.assumptions,
                    uncertainty=pt.uncertainty,
                    extraction_method=pt.extraction_method,
                    validation_status=pt.validation_status,
                )
            )

        for cand in candidates:
            self._add_candidate_tree(cand)

        for dep in dependencies:
            self.db.add(
                InterventionDependencyRecord(
                    dependency_id=dep.dependency_id,
                    analysis_id=analysis_id,
                    source_intervention_id=dep.source_intervention_id,
                    target_intervention_id=dep.target_intervention_id,
                    dependency_type=dep.dependency_type,
                    rationale=dep.rationale,
                    evidence_ids_json=dep.evidence_ids,
                    assumptions_json=dep.assumptions,
                    validation_status=dep.validation_status,
                )
            )

        self.db.commit()
        return rec

    def _add_candidate_tree(self, cand: InterventionCandidateSchema) -> None:
        self.db.add(
            InterventionCandidateRecord(
                intervention_id=cand.intervention_id,
                analysis_id=cand.analysis_id,
                name=cand.name,
                description=cand.description,
                intervention_type=cand.intervention_type,
                time_horizon=cand.time_horizon,
                proposed_start_period=cand.proposed_start_period,
                proposed_duration=cand.proposed_duration,
                target_issue_ids_json=cand.target_issue_ids,
                target_cause_ids_json=cand.target_cause_ids,
                intervention_point_ids_json=cand.intervention_point_ids,
                related_variable_ids_json=cand.related_variable_ids,
                related_relationship_ids_json=cand.related_relationship_ids,
                related_sdg_target_ids_json=cand.related_sdg_target_ids,
                related_policy_ids_json=cand.related_policy_ids,
                target_populations_json=cand.target_population,
                stakeholders_json=cand.stakeholders,
                resource_requirements_json=[r.model_dump() for r in cand.resource_requirements],
                expected_outputs_json=cand.expected_outputs,
                expected_outcomes_json=cand.expected_outcomes,
                potential_impacts_json=cand.potential_impacts,
                assumptions_json=cand.assumptions,
                evidence_ids_json=cand.evidence_ids,
                generation_method=cand.generation_method,
                algorithm_version=cand.algorithm_version,
                source_type=cand.source_type,
                validation_status=cand.validation_status,
                review_status=cand.review_status,
            )
        )
        for fa in cand.feasibility_assessments:
            self.db.add(
                FeasibilityAssessmentRecord(
                    assessment_id=fa.assessment_id,
                    intervention_id=cand.intervention_id,
                    dimension=fa.dimension,
                    status=fa.status,
                    rating=fa.rating,
                    rationale=fa.rationale,
                    evidence_ids_json=fa.evidence_ids,
                    assumptions_json=fa.assumptions,
                    missing_information_json=fa.missing_information,
                    reviewer_notes=fa.reviewer_notes,
                    assessment_method=fa.assessment_method,
                    validation_status=fa.validation_status,
                )
            )
        for rk in cand.risks:
            self.db.add(
                InterventionRiskRecord(
                    risk_id=rk.risk_id,
                    intervention_id=cand.intervention_id,
                    category=rk.category,
                    description=rk.description,
                    potential_cause=rk.potential_cause,
                    potential_consequence=rk.potential_consequence,
                    likelihood_assessment=rk.likelihood_assessment,
                    severity_assessment=rk.severity_assessment,
                    mitigation_options_json=rk.mitigation_options,
                    evidence_ids_json=rk.evidence_ids,
                    assumptions_json=rk.assumptions,
                    risk_origin=rk.risk_origin,
                    validation_status=rk.validation_status,
                )
            )
        if cand.theory_of_change:
            toc = cand.theory_of_change
            self.db.add(
                TheoryOfChangeRecord(
                    toc_id=toc.toc_id,
                    intervention_id=cand.intervention_id,
                    version_number=toc.version_number,
                    inputs_json=[n.model_dump() for n in toc.inputs],
                    activities_json=[n.model_dump() for n in toc.activities],
                    outputs_json=[n.model_dump() for n in toc.outputs],
                    outcomes_json=[n.model_dump() for n in toc.outcomes],
                    impacts_json=[n.model_dump() for n in toc.impacts],
                    causal_links_json=[lk.model_dump() for lk in toc.causal_links],
                    assumptions_json=toc.assumptions,
                    external_factors_json=toc.external_factors,
                    evidence_ids_json=toc.evidence_ids,
                    validation_status=toc.validation_status,
                )
            )
        for ind in cand.indicators:
            self.db.add(
                MonitoringIndicatorRecord(
                    indicator_id=ind.indicator_id,
                    intervention_id=cand.intervention_id,
                    name=ind.name,
                    definition=ind.definition,
                    indicator_level=ind.indicator_level,
                    calculation_formula=ind.calculation_formula,
                    unit=ind.unit,
                    baseline_value=ind.baseline_value,
                    baseline_status=ind.baseline_status,
                    target_value=ind.target_value,
                    target_status=ind.target_status,
                    measurement_frequency=ind.measurement_frequency,
                    data_source=ind.data_source,
                    responsible_party=ind.responsible_party,
                    disaggregation_json=ind.disaggregation,
                    measurement_limitations=ind.measurement_limitations,
                    validation_status=ind.validation_status,
                )
            )

    def get_analysis(self, analysis_id: str) -> InterventionAnalysisRecord | None:
        return self.db.execute(
            select(InterventionAnalysisRecord).where(InterventionAnalysisRecord.analysis_id == analysis_id)
        ).scalar_one_or_none()

    def list_analyses(self, page: int = 1, page_size: int = 20) -> tuple[list[InterventionAnalysisSummary], int]:
        total = self.db.execute(select(func.count(InterventionAnalysisRecord.id))).scalar_one()
        rows = self.db.execute(
            select(InterventionAnalysisRecord)
            .order_by(InterventionAnalysisRecord.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
        items = [
            InterventionAnalysisSummary(
                analysis_id=r.analysis_id,
                issue_id=r.issue_id,
                version_number=r.version_number,
                validation_status=r.validation_status,
                review_status=r.review_status,
                algorithm_version=r.algorithm_version,
                created_at=r.created_at,
            )
            for r in rows
        ]
        return items, total

    def list_points(self, analysis_id: str) -> list[InterventionPointSchema]:
        rows = self.db.execute(
            select(InterventionPointRecord).where(InterventionPointRecord.analysis_id == analysis_id)
        ).scalars().all()
        return [
            InterventionPointSchema(
                intervention_point_id=r.intervention_point_id,
                analysis_id=r.analysis_id,
                name=r.name,
                category=r.category,
                description=r.description,
                related_issue_ids=list(r.related_issue_ids_json),
                related_cause_ids=list(r.related_cause_ids_json),
                related_variable_ids=list(r.related_variable_ids_json),
                related_relationship_ids=list(r.related_relationship_ids_json),
                related_loop_ids=list(r.related_loop_ids_json),
                supporting_evidence_ids=list(r.supporting_evidence_ids_json),
                policy_alignment_ids=list(r.policy_alignment_ids_json),
                dimensions=dict(r.dimensions_json),
                assumptions=list(r.assumptions_json),
                uncertainty=r.uncertainty,
                extraction_method=r.extraction_method,
                validation_status=r.validation_status,
            )
            for r in rows
        ]

    def _to_candidate_schema(self, r: InterventionCandidateRecord) -> InterventionCandidateSchema:
        fa_rows = self.db.execute(
            select(FeasibilityAssessmentRecord).where(FeasibilityAssessmentRecord.intervention_id == r.intervention_id)
        ).scalars().all()
        rk_rows = self.db.execute(
            select(InterventionRiskRecord).where(InterventionRiskRecord.intervention_id == r.intervention_id)
        ).scalars().all()
        dep_rows = self.db.execute(
            select(InterventionDependencyRecord).where(
                InterventionDependencyRecord.source_intervention_id == r.intervention_id
            )
        ).scalars().all()
        toc_row = self.db.execute(
            select(TheoryOfChangeRecord)
            .where(TheoryOfChangeRecord.intervention_id == r.intervention_id)
            .order_by(TheoryOfChangeRecord.version_number.desc())
        ).scalars().first()
        ind_rows = self.db.execute(
            select(MonitoringIndicatorRecord).where(MonitoringIndicatorRecord.intervention_id == r.intervention_id)
        ).scalars().all()

        toc_schema = (
            TheoryOfChangeSchema(
                toc_id=toc_row.toc_id,
                intervention_id=toc_row.intervention_id,
                version_number=toc_row.version_number,
                inputs=[TheoryOfChangeNodeSchema(**x) for x in toc_row.inputs_json],
                activities=[TheoryOfChangeNodeSchema(**x) for x in toc_row.activities_json],
                outputs=[TheoryOfChangeNodeSchema(**x) for x in toc_row.outputs_json],
                outcomes=[TheoryOfChangeNodeSchema(**x) for x in toc_row.outcomes_json],
                impacts=[TheoryOfChangeNodeSchema(**x) for x in toc_row.impacts_json],
                causal_links=[TheoryOfChangeLinkSchema(**x) for x in toc_row.causal_links_json],
                assumptions=list(toc_row.assumptions_json),
                external_factors=list(toc_row.external_factors_json),
                evidence_ids=list(toc_row.evidence_ids_json),
                validation_status=toc_row.validation_status,
            )
            if toc_row
            else None
        )

        return InterventionCandidateSchema(
            intervention_id=r.intervention_id,
            analysis_id=r.analysis_id,
            name=r.name,
            description=r.description,
            intervention_type=r.intervention_type,
            time_horizon=r.time_horizon,  # type: ignore[arg-type]
            proposed_start_period=r.proposed_start_period,
            proposed_duration=r.proposed_duration,
            target_issue_ids=list(r.target_issue_ids_json),
            target_cause_ids=list(r.target_cause_ids_json),
            intervention_point_ids=list(r.intervention_point_ids_json),
            related_variable_ids=list(r.related_variable_ids_json),
            related_relationship_ids=list(r.related_relationship_ids_json),
            related_sdg_target_ids=list(r.related_sdg_target_ids_json),
            related_policy_ids=list(r.related_policy_ids_json),
            target_population=list(r.target_populations_json),
            stakeholders=list(r.stakeholders_json),
            resource_requirements=[ResourceRequirementSchema(**x) for x in r.resource_requirements_json],
            expected_outputs=list(r.expected_outputs_json),
            expected_outcomes=list(r.expected_outcomes_json),
            potential_impacts=list(r.potential_impacts_json),
            feasibility_assessments=[
                FeasibilityAssessmentItem(
                    assessment_id=fa.assessment_id,
                    intervention_id=fa.intervention_id,
                    dimension=fa.dimension,  # type: ignore[arg-type]
                    status=fa.status,  # type: ignore[arg-type]
                    rating=fa.rating,
                    rationale=fa.rationale,
                    evidence_ids=list(fa.evidence_ids_json),
                    assumptions=list(fa.assumptions_json),
                    missing_information=list(fa.missing_information_json),
                    reviewer_notes=fa.reviewer_notes,
                    assessment_method=fa.assessment_method,
                    validation_status=fa.validation_status,
                )
                for fa in fa_rows
            ],
            risks=[
                RiskItemSchema(
                    risk_id=rk.risk_id,
                    intervention_id=rk.intervention_id,
                    category=rk.category,  # type: ignore[arg-type]
                    description=rk.description,
                    potential_cause=rk.potential_cause,
                    potential_consequence=rk.potential_consequence,
                    likelihood_assessment=rk.likelihood_assessment,  # type: ignore[arg-type]
                    severity_assessment=rk.severity_assessment,  # type: ignore[arg-type]
                    mitigation_options=list(rk.mitigation_options_json),
                    evidence_ids=list(rk.evidence_ids_json),
                    assumptions=list(rk.assumptions_json),
                    risk_origin=rk.risk_origin,  # type: ignore[arg-type]
                    validation_status=rk.validation_status,
                )
                for rk in rk_rows
            ],
            dependencies=[
                DependencySchema(
                    dependency_id=d.dependency_id,
                    analysis_id=d.analysis_id,
                    source_intervention_id=d.source_intervention_id,
                    target_intervention_id=d.target_intervention_id,
                    dependency_type=d.dependency_type,  # type: ignore[arg-type]
                    rationale=d.rationale,
                    evidence_ids=list(d.evidence_ids_json),
                    assumptions=list(d.assumptions_json),
                    validation_status=d.validation_status,
                )
                for d in dep_rows
            ],
            theory_of_change=toc_schema,
            indicators=[
                MonitoringIndicatorSchema(
                    indicator_id=ind.indicator_id,
                    intervention_id=ind.intervention_id,
                    name=ind.name,
                    definition=ind.definition,
                    indicator_level=ind.indicator_level,  # type: ignore[arg-type]
                    calculation_formula=ind.calculation_formula,
                    unit=ind.unit,
                    baseline_value=ind.baseline_value,
                    baseline_status=ind.baseline_status,  # type: ignore[arg-type]
                    target_value=ind.target_value,
                    target_status=ind.target_status,  # type: ignore[arg-type]
                    measurement_frequency=ind.measurement_frequency,
                    data_source=ind.data_source,
                    responsible_party=ind.responsible_party,
                    disaggregation=list(ind.disaggregation_json),
                    measurement_limitations=ind.measurement_limitations,
                    validation_status=ind.validation_status,
                )
                for ind in ind_rows
            ],
            assumptions=list(r.assumptions_json),
            evidence_ids=list(r.evidence_ids_json),
            generation_method=r.generation_method,
            algorithm_version=r.algorithm_version,
            source_type=r.source_type,
            validation_status=r.validation_status,
            review_status=r.review_status,
        )

    def get_candidate(self, intervention_id: str) -> InterventionCandidateSchema | None:
        r = self.db.execute(
            select(InterventionCandidateRecord).where(InterventionCandidateRecord.intervention_id == intervention_id)
        ).scalar_one_or_none()
        return self._to_candidate_schema(r) if r else None

    def list_candidates(self, analysis_id: str) -> list[InterventionCandidateSchema]:
        rows = self.db.execute(
            select(InterventionCandidateRecord)
            .where(InterventionCandidateRecord.analysis_id == analysis_id)
            .order_by(InterventionCandidateRecord.id.asc())
        ).scalars().all()
        return [self._to_candidate_schema(r) for r in rows]

    def save_feasibility(self, intervention_id: str, items: list[FeasibilityAssessmentItem]) -> None:
        old = self.db.execute(
            select(FeasibilityAssessmentRecord).where(FeasibilityAssessmentRecord.intervention_id == intervention_id)
        ).scalars().all()
        for row in old:
            self.db.delete(row)
        self.db.flush()
        for fa in items:
            self.db.add(
                FeasibilityAssessmentRecord(
                    assessment_id=fa.assessment_id,
                    intervention_id=intervention_id,
                    dimension=fa.dimension,
                    status=fa.status,
                    rating=fa.rating,
                    rationale=fa.rationale,
                    evidence_ids_json=fa.evidence_ids,
                    assumptions_json=fa.assumptions,
                    missing_information_json=fa.missing_information,
                    reviewer_notes=fa.reviewer_notes,
                    assessment_method=fa.assessment_method,
                    validation_status=fa.validation_status,
                )
            )
        self.db.commit()

    def save_risks(self, intervention_id: str, risks: list[RiskItemSchema]) -> None:
        old = self.db.execute(
            select(InterventionRiskRecord).where(InterventionRiskRecord.intervention_id == intervention_id)
        ).scalars().all()
        for row in old:
            self.db.delete(row)
        self.db.flush()
        for rk in risks:
            self.db.add(
                InterventionRiskRecord(
                    risk_id=rk.risk_id,
                    intervention_id=intervention_id,
                    category=rk.category,
                    description=rk.description,
                    potential_cause=rk.potential_cause,
                    potential_consequence=rk.potential_consequence,
                    likelihood_assessment=rk.likelihood_assessment,
                    severity_assessment=rk.severity_assessment,
                    mitigation_options_json=rk.mitigation_options,
                    evidence_ids_json=rk.evidence_ids,
                    assumptions_json=rk.assumptions,
                    risk_origin=rk.risk_origin,
                    validation_status=rk.validation_status,
                )
            )
        self.db.commit()

    def save_theory_of_change(self, intervention_id: str, toc: TheoryOfChangeSchema) -> TheoryOfChangeSchema:
        latest = self.db.execute(
            select(func.max(TheoryOfChangeRecord.version_number)).where(
                TheoryOfChangeRecord.intervention_id == intervention_id
            )
        ).scalar_one()
        next_ver = (latest or 0) + 1
        toc_out = toc.model_copy(update={"version_number": next_ver})
        self.db.add(
            TheoryOfChangeRecord(
                toc_id=toc_out.toc_id,
                intervention_id=intervention_id,
                version_number=next_ver,
                inputs_json=[n.model_dump() for n in toc_out.inputs],
                activities_json=[n.model_dump() for n in toc_out.activities],
                outputs_json=[n.model_dump() for n in toc_out.outputs],
                outcomes_json=[n.model_dump() for n in toc_out.outcomes],
                impacts_json=[n.model_dump() for n in toc_out.impacts],
                causal_links_json=[lk.model_dump() for lk in toc_out.causal_links],
                assumptions_json=toc_out.assumptions,
                external_factors_json=toc_out.external_factors,
                evidence_ids_json=toc_out.evidence_ids,
                validation_status=toc_out.validation_status,
            )
        )
        self.db.commit()
        return toc_out

    def add_indicator(self, intervention_id: str, ind: MonitoringIndicatorSchema) -> None:
        self.db.add(
            MonitoringIndicatorRecord(
                indicator_id=ind.indicator_id,
                intervention_id=intervention_id,
                name=ind.name,
                definition=ind.definition,
                indicator_level=ind.indicator_level,
                calculation_formula=ind.calculation_formula,
                unit=ind.unit,
                baseline_value=ind.baseline_value,
                baseline_status=ind.baseline_status,
                target_value=ind.target_value,
                target_status=ind.target_status,
                measurement_frequency=ind.measurement_frequency,
                data_source=ind.data_source,
                responsible_party=ind.responsible_party,
                disaggregation_json=ind.disaggregation,
                measurement_limitations=ind.measurement_limitations,
                validation_status=ind.validation_status,
            )
        )
        self.db.commit()

    def save_comparison(
        self,
        *,
        comparison_id: str,
        analysis_id: str,
        candidate_ids: list[str],
        weights: dict[str, float],
        result: dict[str, Any],
        created_by: str,
    ) -> None:
        self.db.add(
            InterventionComparisonRecord(
                comparison_id=comparison_id,
                analysis_id=analysis_id,
                candidate_ids_json=candidate_ids,
                weights_json=weights,
                comparison_result_json=result,
                created_by=created_by,
            )
        )
        self.db.commit()

    def review_candidate(
        self, intervention_id: str, req: InterventionReviewRequest
    ) -> InterventionReviewSchema | None:
        cand = self.db.execute(
            select(InterventionCandidateRecord).where(InterventionCandidateRecord.intervention_id == intervention_id)
        ).scalar_one_or_none()
        if cand is None:
            return None
        prev = cand.review_status
        cand.review_status = req.decision
        cand.validation_status = req.validation_status
        rev = InterventionReviewRecord(
            review_id=f"IREV-{uuid.uuid4().hex[:10].upper()}",
            intervention_id=intervention_id,
            reviewer_id=req.reviewer_id,
            decision=req.decision,
            previous_status=prev,
            new_status=req.decision,
            reviewer_notes=req.reviewer_notes,
            evidence_references_json=req.evidence_references,
        )
        self.db.add(rev)
        self.db.commit()
        self.db.refresh(rev)
        return InterventionReviewSchema(
            review_id=rev.review_id,
            intervention_id=rev.intervention_id,
            reviewer_id=rev.reviewer_id,
            decision=rev.decision,
            previous_status=rev.previous_status,
            new_status=rev.new_status,
            reviewer_notes=rev.reviewer_notes,
            evidence_references=list(rev.evidence_references_json),
            created_at=rev.created_at,
        )
