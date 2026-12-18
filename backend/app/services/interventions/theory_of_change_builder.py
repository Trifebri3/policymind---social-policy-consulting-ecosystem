"""Theory of Change (ToC) builder separating Inputs, Activities, Outputs, Outcomes, and Impacts."""

import uuid

from app.schemas.nlp.interventions import (
    InterventionCandidateSchema,
    TheoryOfChangeLinkSchema,
    TheoryOfChangeNodeSchema,
    TheoryOfChangeSchema,
)


def build_theory_of_change(candidate: InterventionCandidateSchema) -> TheoryOfChangeSchema:
    """Construct a structured Theory of Change preserving assumptions and evidence links."""
    in_id = f"TOC-IN-{uuid.uuid4().hex[:6].upper()}"
    act_id = f"TOC-ACT-{uuid.uuid4().hex[:6].upper()}"
    out_id = f"TOC-OUT-{uuid.uuid4().hex[:6].upper()}"
    ocm_id = f"TOC-OCM-{uuid.uuid4().hex[:6].upper()}"
    imp_id = f"TOC-IMP-{uuid.uuid4().hex[:6].upper()}"

    inputs = [
        TheoryOfChangeNodeSchema(
            node_id=in_id,
            level="input",
            label="Technical staff, institutional mandate, and operational resources",
            description="; ".join(r.description for r in candidate.resource_requirements) or "Required resources",
        )
    ]
    activities = [
        TheoryOfChangeNodeSchema(
            node_id=act_id,
            level="activity",
            label=candidate.name,
            description=candidate.description,
        )
    ]
    outputs = [
        TheoryOfChangeNodeSchema(
            node_id=out_id,
            level="output",
            label=candidate.expected_outputs[0] if candidate.expected_outputs else "Delivered services and trained participants",
            description="Immediate deliverable of executed activities (distinct from outcome).",
        )
    ]
    outcomes = [
        TheoryOfChangeNodeSchema(
            node_id=ocm_id,
            level="outcome",
            label=candidate.expected_outcomes[0] if candidate.expected_outcomes else "Observed practice or institutional change",
            description="Medium-term behavioral, capacity, or system condition change (distinct from impact).",
        )
    ]
    impacts = [
        TheoryOfChangeNodeSchema(
            node_id=imp_id,
            level="impact",
            label=candidate.potential_impacts[0] if candidate.potential_impacts else "Long-term development impact (unverified)",
            description="Long-term structural change; cannot be claimed without empirical evaluation.",
        )
    ]

    links = [
        TheoryOfChangeLinkSchema(
            source_node_id=in_id,
            target_node_id=act_id,
            mechanism_description="Mobilized inputs enable execution of planned activities.",
            assumptions=["Resources are allocated on schedule and staff capacity is available."],
            evidence_ids=list(candidate.evidence_ids),
            validation_status="unvalidated",
        ),
        TheoryOfChangeLinkSchema(
            source_node_id=act_id,
            target_node_id=out_id,
            mechanism_description="Executed activities produce direct outputs.",
            assumptions=["Target participants are reached and engaged."],
            evidence_ids=list(candidate.evidence_ids),
            validation_status="unvalidated",
        ),
        TheoryOfChangeLinkSchema(
            source_node_id=out_id,
            target_node_id=ocm_id,
            mechanism_description="Outputs contribute to practice/institutional adoption.",
            assumptions=["Participants have complementary access to inputs, incentives, and local support."],
            evidence_ids=list(candidate.evidence_ids),
            validation_status="unvalidated",
        ),
        TheoryOfChangeLinkSchema(
            source_node_id=ocm_id,
            target_node_id=imp_id,
            mechanism_description="Sustained outcomes may contribute to long-term development impact.",
            assumptions=["External macro-economic and climate shocks do not offset gains."],
            evidence_ids=list(candidate.evidence_ids),
            validation_status="unvalidated",
        ),
    ]

    return TheoryOfChangeSchema(
        toc_id=f"TOC-{uuid.uuid4().hex[:10].upper()}",
        intervention_id=candidate.intervention_id,
        version_number=1,
        inputs=inputs,
        activities=activities,
        outputs=outputs,
        outcomes=outcomes,
        impacts=impacts,
        causal_links=links,
        assumptions=[
            "Activities do not automatically guarantee outcomes; contextual enabling factors are required.",
            "Long-term impact claims require empirical MEL verification.",
        ],
        external_factors=["Local market conditions", "Climate variability", "Inter-agency budget continuity"],
        evidence_ids=list(candidate.evidence_ids),
        validation_status="unvalidated",
    )
