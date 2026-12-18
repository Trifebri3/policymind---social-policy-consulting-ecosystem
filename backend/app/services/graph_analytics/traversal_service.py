"""Bounded BFS and DFS graph traversal preserving original relationship direction."""

from collections import deque
import time

from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.schemas.nlp.graph_traversal import (
    GraphTraverseRequest,
    GraphTraverseResponse,
    TraversedStep,
)
from app.services.graph.graph_repository import GraphRepository
from app.services.graph_analytics.graph_filter_service import (
    node_matches_filter,
    relationship_matches_filter,
)
from app.services.graph_analytics.graph_projection_service import GraphAnalyticsError


def run_bounded_traversal(
    repo: GraphRepository,
    request: GraphTraverseRequest,
) -> GraphTraverseResponse:
    """Execute bounded BFS or DFS from start_node_id within max_hops and maximum_results."""
    t0 = time.perf_counter()
    start_node = repo.get_node(request.start_node_id)
    if start_node is None:
        raise GraphAnalyticsError(
            "GRAPH_NODE_NOT_FOUND",
            f"Start node '{request.start_node_id}' not found.",
            status_code=404,
        )

    all_nodes, _ = repo.list_nodes(page=1, page_size=1000)
    nodes_by_id: dict[str, GraphNodeSchema] = {n.id: n for n in all_nodes}
    all_rels, _ = repo.list_relationships(page=1, page_size=2000)

    # Build adjacency respecting direction & filters
    adj: dict[str, list[tuple[str, GraphRelationshipSchema, str]]] = {}
    for rel in all_rels:
        if not relationship_matches_filter(rel, request.filters):
            continue
        if request.direction in {"outgoing", "both"}:
            adj.setdefault(rel.source_node_id, []).append((rel.target_node_id, rel, "outgoing"))
        if request.direction in {"incoming", "both"}:
            adj.setdefault(rel.target_node_id, []).append((rel.source_node_id, rel, "incoming"))

    steps: list[TraversedStep] = [
        TraversedStep(hop=0, node=start_node, via_relationship=None, traversed_direction="root")
    ]
    visited: set[str] = {start_node.id}

    if request.algorithm == "bfs":
        queue: deque[tuple[str, int]] = deque([(start_node.id, 0)])
        while queue and len(steps) < request.maximum_results:
            curr_id, hop = queue.popleft()
            if hop >= request.max_hops:
                continue
            for nbr_id, rel, t_dir in adj.get(curr_id, []):
                if nbr_id in visited:
                    continue
                nbr_node = nodes_by_id.get(nbr_id)
                if nbr_node is None or not node_matches_filter(nbr_node, request.filters):
                    continue
                visited.add(nbr_id)
                steps.append(
                    TraversedStep(
                        hop=hop + 1,
                        node=nbr_node,
                        via_relationship=rel if request.include_provenance else None,
                        traversed_direction=t_dir,  # type: ignore[arg-type]
                    )
                )
                if len(steps) >= request.maximum_results:
                    break
                queue.append((nbr_id, hop + 1))
    else:
        # Bounded iterative DFS
        stack: list[tuple[str, int]] = [(start_node.id, 0)]
        while stack and len(steps) < request.maximum_results:
            curr_id, hop = stack.pop()
            if hop >= request.max_hops:
                continue
            for nbr_id, rel, t_dir in reversed(adj.get(curr_id, [])):
                if nbr_id in visited:
                    continue
                nbr_node = nodes_by_id.get(nbr_id)
                if nbr_node is None or not node_matches_filter(nbr_node, request.filters):
                    continue
                visited.add(nbr_id)
                steps.append(
                    TraversedStep(
                        hop=hop + 1,
                        node=nbr_node,
                        via_relationship=rel if request.include_provenance else None,
                        traversed_direction=t_dir,  # type: ignore[arg-type]
                    )
                )
                if len(steps) >= request.maximum_results:
                    break
                stack.append((nbr_id, hop + 1))

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 4)
    return GraphTraverseResponse(
        start_node_id=request.start_node_id,
        algorithm=request.algorithm,
        max_hops=request.max_hops,
        total_visited_nodes=len(visited),
        steps=steps,
        execution_ms=elapsed_ms,
    )
