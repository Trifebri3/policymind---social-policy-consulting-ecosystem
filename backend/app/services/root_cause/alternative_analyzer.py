"""Alternative explanation analyzer grouping competing candidate factors."""

import uuid

from app.schemas.nlp.root_cause import (
    AlternativeExplanationSchema,
    ContradictionFinding,
    RootCauseCandidateSchema,
)


def build_alternative_explanations(
    candidates: list[RootCauseCandidateSchema],
    contradictions: list[ContradictionFinding],
) -> list[AlternativeExplanationSchema]:
    """Group competing candidate factors into structured alternative explanations."""
    if not candidates:
        return []

    by_role: dict[str, list[RootCauseCandidateSchema]] = {}
    for c in candidates:
        by_role.setdefault(c.factor_role, []).append(c)

    alternatives: list[AlternativeExplanationSchema] = []
    for role, group in sorted(by_role.items()):
        names = ", ".join(c.factor_name for c in group[:3])
        sup_ev = sorted({e.evidence_id for c in group for e in c.evidence_links if e.stance == "supports"})
        con_ev = sorted({e.evidence_id for c in group for e in c.evidence_links if e.stance == "contradicts"})

        missing: list[str] = []
        if not sup_ev:
            missing.append("Supporting empirical quotations missing for this explanation group.")
        if any(c.validation_status == "unvalidated" for c in group):
            missing.append("Expert validation required before treating this explanation as established.")

        alternatives.append(
            AlternativeExplanationSchema(
                alternative_id=f"ALT-{uuid.uuid4().hex[:8].upper()}",
                explanation_summary=f"{role.replace('_', ' ').title()} pathway involving: {names}.",
                candidate_ids=[c.candidate_id for c in group],
                supporting_evidence=sup_ev,
                contradicting_evidence=con_ev,
                assumptions=[
                    "Assumes graph relationships in this group reflect documented domain context.",
                ],
                limitations=[
                    "Grouping reflects structural role classification, not proven causal exclusivity.",
                ]
                + (["Contradictory evidence present."] if contradictions and con_ev else []),
                missing_information=missing,
            )
        )
    return alternatives
