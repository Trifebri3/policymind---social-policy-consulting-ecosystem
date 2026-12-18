"""Uncertainty and Evidence Coverage analyzers (without inventing numeric probabilities)."""

import uuid

from app.schemas.nlp.orchestration import OrchestrationState
from app.schemas.nlp.synthesis import (
    EvidenceBundleItem,
    EvidenceCoverageProfile,
    UncertaintyItem,
)


def analyze_uncertainties_and_coverage(
    state: OrchestrationState,
    evidence_bundle: list[EvidenceBundleItem],
) -> tuple[list[UncertaintyItem], EvidenceCoverageProfile]:
    """Identify explicit uncertainty categories and multi-stage evidence coverage."""
    uncertainties: list[UncertaintyItem] = []

    non_syn = [e for e in evidence_bundle if not e.is_synthetic]
    syn = [e for e in evidence_bundle if e.is_synthetic]

    if not non_syn:
        uncertainties.append(
            UncertaintyItem(
                uncertainty_id=f"SUNC-{uuid.uuid4().hex[:8].upper()}",
                category="missing_evidence",
                description="No non-synthetic real-world evidence items were linked to this synthesis.",
                affected_refs=[state.run_id],
            )
        )

    unval_artifacts = [a.artifact_id for a in state.artifact_refs if a.validation_status != "verified"]
    if unval_artifacts:
        uncertainties.append(
            UncertaintyItem(
                uncertainty_id=f"SUNC-{uuid.uuid4().hex[:8].upper()}",
                category="unreviewed_hypotheses",
                description=f"{len(unval_artifacts)} upstream analytical artifact(s) remain unvalidated/draft.",
                affected_refs=unval_artifacts,
            )
        )

    if state.failed_nodes or any(l.status == "failed" for l in state.execution_logs):
        uncertainties.append(
            UncertaintyItem(
                uncertainty_id=f"SUNC-{uuid.uuid4().hex[:8].upper()}",
                category="partial_workflow_execution",
                description="One or more orchestration agents failed or were skipped; synthesis is partial.",
                affected_refs=[l.agent_name for l in state.execution_logs if l.status != "completed"],
            )
        )

    distinct_docs = len({e.document_id for e in non_syn})
    cov_dims = {
        "root_cause_coverage": {"covered": bool(state.root_cause_analysis_id), "non_synthetic_docs": distinct_docs},
        "system_relationship_coverage": {"covered": bool(state.system_thinking_analysis_id)},
        "policy_alignment_coverage": {"covered": bool(state.alignment_analysis_id)},
        "intervention_rationale_coverage": {"covered": bool(state.intervention_analysis_id)},
        "program_matching_coverage": {"covered": bool(state.program_match_analysis_id)},
        "portfolio_contribution_coverage": {"covered": bool(state.portfolio_analysis_id)},
        "recommendation_traceability": {"non_synthetic_citations": len(non_syn), "distinct_documents": distinct_docs},
    }

    profile = EvidenceCoverageProfile(
        dimensions=cov_dims,
        total_non_synthetic_citations=len(non_syn),
        total_synthetic_citations=len(syn),
    )
    return uncertainties, profile
