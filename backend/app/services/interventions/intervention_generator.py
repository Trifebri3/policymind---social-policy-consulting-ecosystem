"""Structured intervention candidate generator with optional LLM abstraction and ID validation."""

from typing import Protocol
import uuid

from app.schemas.nlp.interventions import (
    InterventionCandidateSchema,
    InterventionPointSchema,
    ResourceRequirementSchema,
    TimeHorizon,
)
from app.services.interventions.context_resolver import InterventionContext

INTERVENTION_ALGORITHM_VERSION = "int-design-6b-v1.0"


class LLMInterventionProvider(Protocol):
    """Optional structured LLM provider interface (never required for deterministic workflows)."""

    def generate_candidates(
        self, context: InterventionContext, points: list[InterventionPointSchema]
    ) -> list[InterventionCandidateSchema]: ...


def _horizon_template(horizon: TimeHorizon, point: InterventionPointSchema) -> tuple[str, str, str, str, list[str], list[str]]:
    base = point.name.replace("Intervention Point: ", "").replace("Primary Entry Point: ", "")
    if horizon == "short_term":
        return (
            f"Rapid Capacity & Field Support for {base}",
            "capacity_and_technical_assistance",
            "0-12 months",
            f"Short-term technical assistance and local coordination targeting {base}.",
            ["Trained local practitioners and field facilitators", "Baseline diagnostic brief"],
            ["Improved local operational readiness and adoption of improved practices"],
        )
    if horizon == "medium_term":
        return (
            f"Institutional & System Strengthening for {base}",
            "institutional_and_system_strengthening",
            "1-3 years",
            f"Medium-term program strengthening institutional coordination and delivery mechanisms for {base}.",
            ["Operational standard procedures and inter-agency coordination mechanism"],
            ["Sustained improvement in service delivery and factor resilience"],
        )
    return (
        f"Structural Ecosystem Transformation for {base}",
        "structural_investment_and_governance",
        "3-10 years",
        f"Long-term structural investment and policy alignment addressing {base}.",
        ["Long-term infrastructure or governance framework"],
        ["Structural reduction in vulnerability and improved systemic stability"],
    )


def generate_intervention_candidates(
    *,
    analysis_id: str,
    ctx: InterventionContext,
    points: list[InterventionPointSchema],
    time_horizons: list[TimeHorizon],
    llm_provider: LLMInterventionProvider | None = None,
) -> list[InterventionCandidateSchema]:
    """Generate schema-validated intervention candidates using only verified upstream IDs."""
    if llm_provider is not None:
        try:
            llm_out = llm_provider.generate_candidates(ctx, points)
            if llm_out:
                return llm_out
        except Exception:
            pass  # Deterministic fallback when optional LLM is unavailable

    valid_cause_ids = {c["entity_id"] for c in ctx.root_cause_candidates}
    valid_var_ids = {v["variable_id"] for v in ctx.system_variables}
    valid_rel_ids = {r["relationship_id"] for r in ctx.system_relationships}

    candidates: list[InterventionCandidateSchema] = []
    for pt in points[:4]:
        for horizon in time_horizons:
            # Do not force long-term structural generation if no causal/system context exists
            if horizon == "long_term" and not (pt.related_cause_ids or pt.related_loop_ids or ctx.policy_ids):
                continue

            title, itype, dur, desc, outputs, outcomes = _horizon_template(horizon, pt)
            candidates.append(
                InterventionCandidateSchema(
                    intervention_id=f"INT-{uuid.uuid4().hex[:10].upper()}",
                    analysis_id=analysis_id,
                    name=title[:255],
                    description=desc,
                    intervention_type=itype,
                    time_horizon=horizon,
                    proposed_start_period="Pending institutional approval",
                    proposed_duration=dur,
                    target_issue_ids=list(pt.related_issue_ids),
                    target_cause_ids=[cid for cid in pt.related_cause_ids if cid in valid_cause_ids],
                    intervention_point_ids=[pt.intervention_point_id],
                    related_variable_ids=[vid for vid in pt.related_variable_ids if vid in valid_var_ids],
                    related_relationship_ids=[rid for rid in pt.related_relationship_ids if rid in valid_rel_ids],
                    related_sdg_target_ids=list(ctx.sdg_target_ids),
                    related_policy_ids=list(ctx.policy_ids),
                    target_population=[],
                    stakeholders=[],
                    resource_requirements=[
                        ResourceRequirementSchema(
                            resource_category="human_resources",
                            description="Technical facilitators and local implementing staff (cost not yet estimated).",
                            quantity=None,
                            unit="person",
                            estimated_cost=None,
                            currency="IDR",
                            cost_basis=None,
                            estimate_status="not_estimated",
                            source_ids=[],
                        )
                    ],
                    expected_outputs=outputs,
                    expected_outcomes=outcomes,
                    potential_impacts=[f"Potential long-term contribution toward resolving '{ctx.issue_name}' (unverified)."],
                    assumptions=[
                        "Generated as an unvalidated candidate alternative; requires local feasibility and expert review."
                    ],
                    evidence_ids=list(pt.supporting_evidence_ids),
                    generation_method="deterministic_template",
                    algorithm_version=INTERVENTION_ALGORITHM_VERSION,
                    source_type="generated_candidate",
                    validation_status="unvalidated",
                    review_status="pending",
                )
            )

    return candidates
