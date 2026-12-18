"""6-dimension feasibility assessor without fabricating financial estimates or ratings."""

import uuid

from app.schemas.nlp.interventions import (
    FeasibilityAssessRequest,
    FeasibilityAssessmentItem,
    FeasibilityDimension,
    InterventionCandidateSchema,
)

ALL_FEASIBILITY_DIMENSIONS: list[FeasibilityDimension] = [
    "technical",
    "financial",
    "institutional",
    "social",
    "environmental",
    "operational",
]


def assess_intervention_feasibility(
    candidate: InterventionCandidateSchema,
    req: FeasibilityAssessRequest | None = None,
) -> list[FeasibilityAssessmentItem]:
    """Assess 6 feasibility dimensions; missing data remains 'insufficient_information' (never low)."""
    dims = (req.dimensions if req and req.dimensions else ALL_FEASIBILITY_DIMENSIONS)
    results: list[FeasibilityAssessmentItem] = []

    for dim in dims:
        if dim == "financial":
            if req and req.available_budget_idr is not None:
                results.append(
                    FeasibilityAssessmentItem(
                        assessment_id=f"FA-{uuid.uuid4().hex[:10].upper()}",
                        intervention_id=candidate.intervention_id,
                        dimension="financial",
                        status="moderate",
                        rating="moderate",
                        rationale=f"Budget envelope of {req.available_budget_idr:,.0f} IDR provided; unit cost breakdown still required.",
                        evidence_ids=list(candidate.evidence_ids),
                        assumptions=["Assumes budget allocation covers initial operational phase."],
                        missing_information=["Detailed unit-cost schedule and maintenance budget."],
                        assessment_method="rule_based",
                        validation_status="unvalidated",
                    )
                )
            else:
                results.append(
                    FeasibilityAssessmentItem(
                        assessment_id=f"FA-{uuid.uuid4().hex[:10].upper()}",
                        intervention_id=candidate.intervention_id,
                        dimension="financial",
                        status="insufficient_information",
                        rating=None,
                        rationale="No verified cost or funding availability data provided (cost marked not_estimated).",
                        evidence_ids=[],
                        assumptions=[],
                        missing_information=["Estimated capital/operating cost", "Funding source"],
                        assessment_method="rule_based",
                        validation_status="unvalidated",
                    )
                )
        elif dim == "institutional":
            if req and req.institutional_mandate_verified and candidate.related_policy_ids:
                results.append(
                    FeasibilityAssessmentItem(
                        assessment_id=f"FA-{uuid.uuid4().hex[:10].upper()}",
                        intervention_id=candidate.intervention_id,
                        dimension="institutional",
                        status="high",
                        rating="high",
                        rationale="Institutional mandate verified and linked to aligned policy document(s).",
                        evidence_ids=list(candidate.evidence_ids),
                        assumptions=[],
                        missing_information=[],
                        assessment_method="rule_based",
                        validation_status="unvalidated",
                    )
                )
            else:
                results.append(
                    FeasibilityAssessmentItem(
                        assessment_id=f"FA-{uuid.uuid4().hex[:10].upper()}",
                        intervention_id=candidate.intervention_id,
                        dimension="institutional",
                        status="insufficient_information",
                        rating=None,
                        rationale="Institutional mandate and inter-agency authority not yet verified.",
                        evidence_ids=[],
                        assumptions=[],
                        missing_information=["Responsible implementing agency mandate"],
                        assessment_method="rule_based",
                        validation_status="unvalidated",
                    )
                )
        elif dim == "technical":
            status = "moderate" if (req and req.technical_notes) else "insufficient_information"
            results.append(
                FeasibilityAssessmentItem(
                    assessment_id=f"FA-{uuid.uuid4().hex[:10].upper()}",
                    intervention_id=candidate.intervention_id,
                    dimension="technical",
                    status=status,  # type: ignore[arg-type]
                    rating=status if status == "moderate" else None,
                    rationale=req.technical_notes if (req and req.technical_notes) else "Technical capacity and infrastructure requirements not yet assessed.",
                    evidence_ids=list(candidate.evidence_ids),
                    assumptions=[],
                    missing_information=[] if status == "moderate" else ["Technical expertise and infrastructure readiness"],
                    assessment_method="rule_based",
                    validation_status="unvalidated",
                )
            )
        else:
            results.append(
                FeasibilityAssessmentItem(
                    assessment_id=f"FA-{uuid.uuid4().hex[:10].upper()}",
                    intervention_id=candidate.intervention_id,
                    dimension=dim,
                    status="not_assessed",
                    rating=None,
                    rationale=f"{dim.capitalize()} feasibility requires local stakeholder or contextual assessment.",
                    evidence_ids=[],
                    assumptions=[],
                    missing_information=[f"Local {dim} assessment data"],
                    assessment_method="rule_based",
                    validation_status="unvalidated",
                )
            )

    return results
