"""Risk analyzer across 8 risk categories preserving origin and uncertainty."""

import uuid

from app.schemas.nlp.interventions import (
    InterventionCandidateSchema,
    RiskAssessRequest,
    RiskCategory,
    RiskItemSchema,
)

ALL_RISK_CATEGORIES: list[RiskCategory] = [
    "financial",
    "operational",
    "institutional",
    "social",
    "environmental",
    "political_governance",
    "technology",
    "sustainability",
]

_DEFAULT_RISK_TEMPLATES: dict[RiskCategory, tuple[str, str, str, list[str]]] = {
    "financial": (
        "Funding continuity or unit-cost escalation risk during implementation.",
        "Cost estimates are incomplete or dependent on annual budget cycles.",
        "Delayed or scaled-down delivery.",
        ["Conduct detailed cost-benefit and multi-year budget planning."],
    ),
    "operational": (
        "Field delivery capacity and logistics coordination constraints.",
        "Limited local technical personnel or fragmented delivery schedules.",
        "Reduced coverage or implementation delays.",
        ["Establish clear operational SOPs and phased field deployment."],
    ),
    "institutional": (
        "Unclear inter-agency mandate or weak coordination across government levels.",
        "Overlapping responsibilities between regional and sectoral agencies.",
        "Duplication of effort or stalled approvals.",
        ["Formalize joint steering/coordination mandate prior to launch."],
    ),
    "social": (
        "Low community participation or uneven access among vulnerable groups.",
        "Program design may not match local socio-economic constraints.",
        "Exclusion of small-scale or marginalized households.",
        ["Co-design delivery channels with local community organizations."],
    ),
    "environmental": (
        "Unintended ecological trade-offs (e.g., water stress or land pressure).",
        "Resource extraction or land-use shifts without environmental safeguards.",
        "Long-term degradation of natural resource base.",
        ["Integrate environmental safeguard screening before scaling."],
    ),
    "political_governance": (
        "Policy priority shifts across administrative terms.",
        "Lack of statutory anchoring or multi-term commitment.",
        "Program discontinuation before medium/long-term outcomes materialize.",
        ["Anchor intervention within statutory planning documents (RPJMD/Renstra)."],
    ),
    "technology": (
        "Dependency on external tools or maintenance capacity gaps.",
        "Insufficient local technical support for deployed systems.",
        "Early abandonment of technical tools.",
        ["Include local maintenance training and low-complexity fallback options."],
    ),
    "sustainability": (
        "Post-program continuation risk once external support ends.",
        "Lack of local revenue or institutional ownership.",
        "Outcomes revert after initial project cycle.",
        ["Design phased handover and local institutional capacity milestones."],
    ),
}


def analyze_intervention_risks(
    candidate: InterventionCandidateSchema,
    req: RiskAssessRequest | None = None,
) -> list[RiskItemSchema]:
    """Generate structured candidate risks with unknown likelihood/severity unless evidence supports them."""
    cats = req.categories if (req and req.categories) else ["financial", "operational", "institutional", "social", "sustainability"]
    risks: list[RiskItemSchema] = []
    for cat in cats:
        desc, cause, conseq, mits = _DEFAULT_RISK_TEMPLATES[cat]  # type: ignore[index]
        risks.append(
            RiskItemSchema(
                risk_id=f"RSK-{uuid.uuid4().hex[:10].upper()}",
                intervention_id=candidate.intervention_id,
                category=cat,  # type: ignore[arg-type]
                description=desc,
                potential_cause=cause,
                potential_consequence=conseq,
                likelihood_assessment="unknown",
                severity_assessment="unknown",
                mitigation_options=mits,
                evidence_ids=list(candidate.evidence_ids),
                assumptions=["Candidate risk proposed for expert review; likelihood/severity not empirically measured."],
                risk_origin="ai_generated_candidate",
                validation_status="unvalidated",
            )
        )
    return risks
