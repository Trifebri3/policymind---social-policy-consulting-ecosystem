"""Cross-source Contradiction Detector preserving contextual, temporal, and geographic differences."""

import uuid

from sqlalchemy.orm import Session

from app.repositories.alignment_repository import AlignmentRepository
from app.repositories.root_cause_repository import RootCauseRepository
from app.schemas.nlp.orchestration import OrchestrationState
from app.schemas.nlp.synthesis import ContradictionItem, EvidenceBundleItem


def detect_synthesis_contradictions(
    db: Session,
    state: OrchestrationState,
    evidence_bundle: list[EvidenceBundleItem],
) -> list[ContradictionItem]:
    """Detect opposing evidence, RCA contradictions, and policy conflicts without resolving arbitrarily."""
    contradictions: list[ContradictionItem] = []

    supports = [e for e in evidence_bundle if e.stance == "supports" and not e.is_synthetic]
    opposes = [e for e in evidence_bundle if e.stance == "contradicts" and not e.is_synthetic]
    if supports and opposes:
        contradictions.append(
            ContradictionItem(
                contradiction_id=f"SCTR-{uuid.uuid4().hex[:8].upper()}",
                contradiction_type="direct_contradiction",
                claim_a_ref=supports[0].claim_id or supports[0].evidence_id,
                claim_b_ref=opposes[0].claim_id or opposes[0].evidence_id,
                source_refs=[supports[0].document_id, opposes[0].document_id],
                explanation="Supporting and contradicting evidence items exist in the aggregated evidence bundle.",
                contextual_differences=["Requires comparison of study period, sample population, and indicator definition."],
            )
        )

    if state.root_cause_analysis_id:
        rca_rep = RootCauseRepository(db).get_analysis(state.root_cause_analysis_id)
        if rca_rep:
            for c in rca_rep.report_json.get("contradictions", []):
                ctype = (
                    "geographic_difference"
                    if c.get("contradiction_type") == "geographic_scope_mismatch"
                    else "direct_contradiction"
                )
                contradictions.append(
                    ContradictionItem(
                        contradiction_id=f"SCTR-{uuid.uuid4().hex[:8].upper()}",
                        contradiction_type=ctype,  # type: ignore[arg-type]
                        claim_a_ref=c.get("claim_a", ""),
                        claim_b_ref=c.get("claim_b", ""),
                        source_refs=list(c.get("source_refs", [])),
                        explanation=c.get("description", "Contradiction reported by Root Cause Analysis."),
                    )
                )

    if state.alignment_analysis_id:
        for conf in AlignmentRepository(db).list_conflicts(state.alignment_analysis_id):
            contradictions.append(
                ContradictionItem(
                    contradiction_id=f"SCTR-{uuid.uuid4().hex[:8].upper()}",
                    contradiction_type="contextual_difference",
                    claim_a_ref=conf.policy_ids[0] if conf.policy_ids else "",
                    claim_b_ref=conf.policy_ids[1] if len(conf.policy_ids) > 1 else "",
                    source_refs=list(conf.policy_ids),
                    explanation=conf.comparison_rationale,
                    contextual_differences=[conf.uncertainty] if conf.uncertainty else [],
                )
            )

    return contradictions
