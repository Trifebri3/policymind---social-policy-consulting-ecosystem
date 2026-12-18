"""Monitoring, Evaluation & Learning (MEL) indicator designer without fabricating baselines/targets."""

import uuid

from app.schemas.nlp.interventions import (
    InterventionCandidateSchema,
    MonitoringIndicatorCreateRequest,
    MonitoringIndicatorSchema,
)


def create_monitoring_indicator(
    intervention_id: str,
    req: MonitoringIndicatorCreateRequest,
) -> MonitoringIndicatorSchema:
    """Create a validated MEL indicator marking missing baseline/target explicitly."""
    return MonitoringIndicatorSchema(
        indicator_id=f"IND-{uuid.uuid4().hex[:10].upper()}",
        intervention_id=intervention_id,
        name=req.name.strip(),
        definition=req.definition.strip(),
        indicator_level=req.indicator_level,
        calculation_formula=req.calculation_formula.strip(),
        unit=req.unit,
        baseline_value=req.baseline_value,
        baseline_status="provided" if req.baseline_value else "baseline_required",
        target_value=req.target_value,
        target_status="provided" if req.target_value else "target_not_defined",
        measurement_frequency=req.measurement_frequency,
        data_source=req.data_source or "measurement_plan_required",
        responsible_party=req.responsible_party,
        disaggregation=req.disaggregation,
        measurement_limitations=req.measurement_limitations or "Baseline and target values require empirical verification.",
        validation_status="unvalidated",
    )


def build_default_mel_indicators(candidate: InterventionCandidateSchema) -> list[MonitoringIndicatorSchema]:
    """Build baseline-required MEL indicator templates across output, outcome, and impact levels."""
    return [
        MonitoringIndicatorSchema(
            indicator_id=f"IND-{uuid.uuid4().hex[:10].upper()}",
            intervention_id=candidate.intervention_id,
            name=f"Output reach for {candidate.name[:80]}",
            definition="Number of target participants or units receiving direct intervention output.",
            indicator_level="output",
            calculation_formula="COUNT(distinct_beneficiaries_receiving_output)",
            unit="participants",
            baseline_value=None,
            baseline_status="baseline_required",
            target_value=None,
            target_status="target_not_defined",
            measurement_frequency="quarterly",
            data_source="measurement_plan_required",
            disaggregation=["region", "gender", "target_group"],
            measurement_limitations="Output count does not measure behavioral adoption or impact.",
            validation_status="unvalidated",
        ),
        MonitoringIndicatorSchema(
            indicator_id=f"IND-{uuid.uuid4().hex[:10].upper()}",
            intervention_id=candidate.intervention_id,
            name=f"Outcome adoption rate for {candidate.name[:80]}",
            definition="Proportion of reached participants adopting the promoted practice or mechanism.",
            indicator_level="outcome",
            calculation_formula="(adopting_participants / total_reached_participants) * 100",
            unit="percentage",
            baseline_value=None,
            baseline_status="baseline_required",
            target_value=None,
            target_status="target_not_defined",
            measurement_frequency="semi_annual",
            data_source="measurement_plan_required",
            disaggregation=["region", "gender", "target_group"],
            measurement_limitations="Requires follow-up survey; baseline_required.",
            validation_status="unvalidated",
        ),
    ]
