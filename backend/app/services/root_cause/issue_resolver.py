"""Canonical Issue Resolution against Knowledge Graph nodes without unsafe auto-selection."""

from dataclasses import dataclass

from app.schemas.nlp.graph import GraphNodeSchema
from app.schemas.nlp.root_cause import IssueResolutionCandidate
from app.services.entity_resolution.normalizer import normalize_for_resolution
from app.services.entity_resolution.similarity_matcher import compute_string_similarity
from app.services.graph.graph_repository import GraphRepository


class RootCauseError(Exception):
    """Structured error raised by Sprint 5A Root Cause services."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


@dataclass
class IssueResolutionOutcome:
    resolved_node: GraphNodeSchema | None
    ambiguous_candidates: list[IssueResolutionCandidate]
    matching_method: str


def resolve_target_issue(
    repo: GraphRepository,
    *,
    issue_id: str | None = None,
    issue_query: str | None = None,
    domain_filters: list[str] | None = None,
    similarity_threshold: float = 0.45,
) -> IssueResolutionOutcome:
    """Resolve an issue_id or issue_query to a canonical Issue node, flagging ambiguity."""
    if issue_id and issue_id.strip():
        node = repo.get_node(issue_id.strip())
        if node is None:
            raise RootCauseError("ISSUE_NOT_FOUND", f"Issue node '{issue_id}' not found in Knowledge Graph.", 404)
        return IssueResolutionOutcome(
            resolved_node=node,
            ambiguous_candidates=[
                IssueResolutionCandidate(
                    issue_id=node.id,
                    canonical_name=node.canonical_name,
                    domain=node.domain,
                    matching_method="exact_id",
                    similarity_score=1.0,
                    explanation="Matched exact canonical issue_id.",
                )
            ],
            matching_method="exact_id",
        )

    assert issue_query is not None
    q_key, q_canon = normalize_for_resolution(issue_query)
    issue_nodes, _ = repo.list_nodes(node_type="Issue", page=1, page_size=500)
    if domain_filters:
        filtered = [n for n in issue_nodes if n.domain in domain_filters]
        if filtered:
            issue_nodes = filtered

    if not issue_nodes:
        raise RootCauseError("ISSUE_NOT_FOUND", f"No Issue nodes found matching '{issue_query}'.", 404)

    scored: list[tuple[GraphNodeSchema, str, float, str]] = []
    for node in issue_nodes:
        n_key, _ = normalize_for_resolution(node.canonical_name)
        if n_key == q_key:
            return IssueResolutionOutcome(
                resolved_node=node,
                ambiguous_candidates=[
                    IssueResolutionCandidate(
                        issue_id=node.id,
                        canonical_name=node.canonical_name,
                        domain=node.domain,
                        matching_method="exact_name",
                        similarity_score=1.0,
                        explanation="Exact canonical name match after normalization.",
                    )
                ],
                matching_method="exact_name",
            )
        sim = compute_string_similarity(q_key, n_key)
        if q_key in n_key or n_key in q_key:
            sim = max(sim, 0.85)
            method = "alias_or_substring"
            expl = "Substring/alias overlap with canonical issue name."
        else:
            method = "fuzzy_string"
            expl = f"String similarity ({sim:.2f}) with canonical issue name."

        if sim >= similarity_threshold:
            scored.append((node, method, sim, expl))

    if not scored:
        raise RootCauseError("ISSUE_NOT_FOUND", f"No Issue nodes matched query '{issue_query}'.", 404)

    scored.sort(key=lambda x: x[2], reverse=True)
    top_score = scored[0][2]
    close_candidates = [s for s in scored if (top_score - s[2]) <= 0.15]

    if len(close_candidates) >= 2:
        return IssueResolutionOutcome(
            resolved_node=None,
            ambiguous_candidates=[
                IssueResolutionCandidate(
                    issue_id=n.id,
                    canonical_name=n.canonical_name,
                    domain=n.domain,
                    matching_method=m,
                    similarity_score=sc,
                    explanation=ex,
                )
                for n, m, sc, ex in close_candidates
            ],
            matching_method="ambiguous_selection_required",
        )

    winner = scored[0]
    return IssueResolutionOutcome(
        resolved_node=winner[0],
        ambiguous_candidates=[
            IssueResolutionCandidate(
                issue_id=winner[0].id,
                canonical_name=winner[0].canonical_name,
                domain=winner[0].domain,
                matching_method=winner[1],
                similarity_score=winner[2],
                explanation=winner[3],
            )
        ],
        matching_method=winner[1],
    )
