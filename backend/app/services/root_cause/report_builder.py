"""Structured, auditable Root Cause Analysis report builder."""

from datetime import UTC, datetime
from typing import Any

from app.schemas.nlp.graph import GraphNodeSchema
from app.schemas.nlp.root_cause import (
    AlternativeExplanationSchema,
    ContradictionFinding,
    EvidenceGapSchema,
    IssueResolutionCandidate,
    RootCauseAnalyzeRequest,
    RootCauseCandidateSchema,
    RootCauseReportSchema,
)

RCA_ALGORITHM_VERSION = "rca-rule-based-5a-v1.0"


def build_root_cause_report(
    *,
    analysis_id: str,
    target_issue: GraphNodeSchema,
    resolution_candidates: list[IssueResolutionCandidate],
    candidates: list[RootCauseCandidateSchema],
    contradictions: list[ContradictionFinding],
    alternatives: list[AlternativeExplanationSchema],
    evidence_gaps: list[EvidenceGapSchema],
    request: RootCauseAnalyzeRequest,
    sensitivity: dict[str, Any],
    graph_snapshot_reference: str,
    execution_ms: float,
) -> RootCauseReportSchema:
    """Assemble the final auditable Root Cause Analysis Report."""
    assumptions = [
        f"Upstream graph traversal bounded to max_hops={request.max_hops}.",
        "Graph connectivity and centrality do not establish causal proof.",
        f"Ranking profile '{request.ranking_profile}' is a heuristic ordering, not a causal probability.",
    ]
    limitations = [
        "Baseline factor classification uses deterministic rules rather than a trained ML model.",
        "Unvalidated candidates and reported causal claims remain hypotheses until expert validation.",
    ]
    if not candidates:
        limitations.append("No upstream candidates matched the requested graph and governance filters.")

    return RootCauseReportSchema(
        analysis_id=analysis_id,
        status="completed",
        target_issue={
            "issue_id": target_issue.id,
            "canonical_name": target_issue.canonical_name,
            "domain": target_issue.domain,
            "validation_status": target_issue.validation_status,
            "original_query": request.issue_query,
        },
        ambiguous_candidates=resolution_candidates,
        candidates=candidates,
        contradictions=contradictions,
        alternative_explanations=alternatives,
        evidence_gaps=evidence_gaps,
        assumptions=assumptions,
        limitations=limitations,
        algorithm_version=RCA_ALGORITHM_VERSION,
        configuration_snapshot={
            **request.model_dump(mode="json"),
            "sensitivity_analysis": sensitivity,
        },
        graph_snapshot_reference=graph_snapshot_reference,
        execution_ms=execution_ms,
        created_at=datetime.now(UTC),
    )
