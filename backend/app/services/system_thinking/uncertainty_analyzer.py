"""Uncertainty and assumption analyzer for System Thinking models."""

import uuid

from app.schemas.nlp.system_thinking import (
    CausalRelationshipSchema,
    FeedbackLoopSchema,
    SystemAssumptionSchema,
    UncertaintyFindingSchema,
)
from app.services.system_thinking.variable_normalizer import AmbiguousVariablePair


def analyze_system_uncertainties(
    *,
    relationships: list[CausalRelationshipSchema],
    loops: list[FeedbackLoopSchema],
    ambiguous_pairs: list[AmbiguousVariablePair],
    timed_out: bool = False,
) -> tuple[list[UncertaintyFindingSchema], list[SystemAssumptionSchema]]:
    """Collect explicit uncertainty findings and modeling assumptions preserving affected IDs."""
    findings: list[UncertaintyFindingSchema] = []
    assumptions: list[SystemAssumptionSchema] = [
        SystemAssumptionSchema(
            assumption_id=f"ASM-{uuid.uuid4().hex[:8].upper()}",
            category="conceptual_scope",
            description=(
                "Causal Loop Diagram represents qualitative conceptual hypotheses; "
                "it does not run quantitative stock-flow simulations or prove empirical causality."
            ),
            affected_ids=[],
        )
    ]

    missing_ev = [r.relationship_id for r in relationships if not r.evidence_ids]
    if missing_ev:
        findings.append(
            UncertaintyFindingSchema(
                finding_id=f"UNC-{uuid.uuid4().hex[:8].upper()}",
                category="missing_relationship_evidence",
                description="Relationships without linked source evidence quotations.",
                affected_ids=missing_ev,
            )
        )

    unknown_pol = [r.relationship_id for r in relationships if r.polarity == "unknown"]
    if unknown_pol:
        findings.append(
            UncertaintyFindingSchema(
                finding_id=f"UNC-{uuid.uuid4().hex[:8].upper()}",
                category="unknown_polarity",
                description="Relationships whose directional polarity cannot be determined from current sources.",
                affected_ids=unknown_pol,
            )
        )

    assoc_only = [r.relationship_id for r in relationships if r.relationship_type == "association_only"]
    if assoc_only:
        findings.append(
            UncertaintyFindingSchema(
                finding_id=f"UNC-{uuid.uuid4().hex[:8].upper()}",
                category="association_only_edges",
                description="Co-occurrence or associative relationships not established as causal mechanisms.",
                affected_ids=assoc_only,
            )
        )

    unvalidated_loops = [lp.loop_id for lp in loops if lp.validation_status != "expert_validated"]
    if unvalidated_loops:
        findings.append(
            UncertaintyFindingSchema(
                finding_id=f"UNC-{uuid.uuid4().hex[:8].upper()}",
                category="unvalidated_loops",
                description="Detected feedback loops pending expert review and validation.",
                affected_ids=unvalidated_loops,
            )
        )

    if ambiguous_pairs:
        findings.append(
            UncertaintyFindingSchema(
                finding_id=f"UNC-{uuid.uuid4().hex[:8].upper()}",
                category="ambiguous_variable_matches",
                description="Similar variable names kept separate to prevent unsafe automatic merging.",
                affected_ids=[p.variable_a_id for p in ambiguous_pairs] + [p.variable_b_id for p in ambiguous_pairs],
            )
        )

    if timed_out:
        findings.append(
            UncertaintyFindingSchema(
                finding_id=f"UNC-{uuid.uuid4().hex[:8].upper()}",
                category="loop_enumeration_timeout",
                description="Bounded cycle enumeration stopped early due to configured query timeout.",
                affected_ids=[],
            )
        )

    return findings, assumptions
