"""Bounded upstream Knowledge Graph retriever for Root Cause Analysis."""

from collections import deque
from dataclasses import dataclass, field
import uuid

from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.schemas.nlp.graph_traversal import GraphFilterSpec
from app.schemas.nlp.root_cause import CandidatePathSchema, RootCauseAnalyzeRequest
from app.services.graph.graph_repository import GraphRepository
from app.services.graph_analytics.graph_filter_service import (
    node_matches_filter,
    relationship_matches_filter,
)


@dataclass
class UpstreamCandidateData:
    """Upstream node with all deduplicated paths and incoming relationships toward the target issue."""

    node: GraphNodeSchema
    min_hop: int
    paths: list[CandidatePathSchema] = field(default_factory=list)
    relationships: list[GraphRelationshipSchema] = field(default_factory=list)


def retrieve_upstream_candidates(
    repo: GraphRepository,
    target_issue: GraphNodeSchema,
    request: RootCauseAnalyzeRequest,
    max_results: int = 100,
) -> dict[str, UpstreamCandidateData]:
    """Retrieve bounded upstream nodes and paths leading to target_issue."""
    allowed_rels = ["CAUSES", "MAY_CONTRIBUTE_TO", "EXACERBATES", "AFFECTS", "DEPENDS_ON"]
    if request.include_associations:
        allowed_rels.append("ASSOCIATED_WITH")

    spec = GraphFilterSpec(
        domains=request.domain_filters,
        geographic_scope=request.geographic_scope,
        node_types=["Cause", "Issue", "Impact", "Policy", "Program", "Intervention", "Entity", "Indicator"],
        relationship_types=allowed_rels,
        has_evidence=True if request.require_approved_evidence else None,
        mode="exploration" if request.include_unreviewed_candidates else "decision_support",
    )

    all_nodes, _ = repo.list_nodes(page=1, page_size=1000)
    nodes_by_id = {n.id: n for n in all_nodes}
    all_rels, _ = repo.list_relationships(page=1, page_size=2000)

    # Incoming adjacency: target_node_id -> list[(source_node_id, relationship)]
    incoming: dict[str, list[tuple[str, GraphRelationshipSchema]]] = {}
    for rel in all_rels:
        if not relationship_matches_filter(rel, spec):
            continue
        incoming.setdefault(rel.target_node_id, []).append((rel.source_node_id, rel))

    candidates: dict[str, UpstreamCandidateData] = {}
    # BFS upstream from target_issue carrying (current_node_id, hop, path_nodes, path_rels)
    queue: deque[tuple[str, int, list[str], list[GraphRelationshipSchema]]] = deque(
        [(target_issue.id, 0, [target_issue.id], [])]
    )
    seen_path_keys: set[tuple[str, ...]] = set()

    while queue and len(candidates) < max_results:
        curr_id, hop, p_nodes, p_rels = queue.popleft()
        if hop >= request.max_hops:
            continue

        for src_id, rel in incoming.get(curr_id, []):
            if src_id in p_nodes:
                continue  # Prevent cycles
            src_node = nodes_by_id.get(src_id)
            if src_node is None or not node_matches_filter(src_node, spec):
                continue

            new_p_nodes = [src_id] + p_nodes
            new_p_rels = [rel] + p_rels
            path_key = tuple(new_p_nodes)
            if path_key in seen_path_keys:
                continue
            seen_path_keys.add(path_key)

            path_schema = CandidatePathSchema(
                path_id=f"RCP-{uuid.uuid4().hex[:8].upper()}",
                hop_count=hop + 1,
                node_ids=new_p_nodes,
                relationship_ids=[r.relationship_id for r in new_p_rels],
                relationship_types=[r.relationship_type for r in new_p_rels],
                causal_statuses=[r.causal_status for r in new_p_rels],
            )

            if src_id not in candidates:
                candidates[src_id] = UpstreamCandidateData(
                    node=src_node,
                    min_hop=hop + 1,
                    paths=[path_schema],
                    relationships=[rel],
                )
            else:
                candidates[src_id].min_hop = min(candidates[src_id].min_hop, hop + 1)
                candidates[src_id].paths.append(path_schema)
                if rel.relationship_id not in {r.relationship_id for r in candidates[src_id].relationships}:
                    candidates[src_id].relationships.append(rel)

            queue.append((src_id, hop + 1, new_p_nodes, new_p_rels))

    return candidates
