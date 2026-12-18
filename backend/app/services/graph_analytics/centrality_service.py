"""Centrality analytics service (Degree, Betweenness, Closeness, PageRank)."""

import time

from app.infrastructure.graph_analytics.networkx_adapter import (
    build_nx_graph,
    compute_centrality_metrics,
)
from app.schemas.nlp.graph_analytics import (
    CentralityRequest,
    CentralityResponse,
    NodeCentralityScores,
    ProjectionScope,
)
from app.services.graph.graph_repository import GraphRepository
from app.services.graph_analytics.graph_projection_service import (
    GraphAnalyticsError,
    project_subgraph,
    scope_to_filter_spec,
)

CENTRALITY_ALGORITHM_VERSION = "networkx-3.7-v1"


def run_centrality_analysis(
    repo: GraphRepository,
    request: CentralityRequest,
) -> CentralityResponse:
    """Compute structural centrality metrics on a controlled subgraph projection."""
    t0 = time.perf_counter()
    spec = scope_to_filter_spec(request.scope)
    nodes, rels = project_subgraph(repo, spec)
    nodes_by_id = {n.id: n for n in nodes}

    g = build_nx_graph(nodes, rels, directed=request.scope.directed)
    raw_scores = compute_centrality_metrics(g, request.algorithms)

    items: list[NodeCentralityScores] = []
    for nid, sc in raw_scores.items():
        node = nodes_by_id[nid]
        items.append(
            NodeCentralityScores(
                node_id=nid,
                canonical_name=node.canonical_name,
                node_type=node.node_type,
                degree=sc.get("degree"),
                betweenness=sc.get("betweenness"),
                closeness=sc.get("closeness"),
                pagerank=sc.get("pagerank"),
            )
        )

    primary_alg = request.algorithms[0] if request.algorithms else "degree"
    items.sort(key=lambda x: getattr(x, primary_alg) or 0.0, reverse=True)

    return CentralityResponse(
        backend="networkx",
        directed=request.scope.directed,
        node_count=len(nodes),
        edge_count=len(rels),
        algorithm_version=CENTRALITY_ALGORITHM_VERSION,
        results=items[: request.top_k],
        execution_ms=round((time.perf_counter() - t0) * 1000.0, 4),
    )


def get_single_node_centrality(
    repo: GraphRepository,
    node_id: str,
    mode: str = "exploration",
) -> NodeCentralityScores:
    """Compute all 4 centrality metrics for a single node within its projected graph."""
    if repo.get_node(node_id) is None:
        raise GraphAnalyticsError("GRAPH_NODE_NOT_FOUND", f"Node '{node_id}' not found.", 404)

    req = CentralityRequest(
        scope=ProjectionScope(mode=mode, directed=True),  # type: ignore[arg-type]
        algorithms=["degree", "betweenness", "closeness", "pagerank"],
        top_k=200,
    )
    res = run_centrality_analysis(repo, req)
    for item in res.results:
        if item.node_id == node_id:
            return item
    raise GraphAnalyticsError(
        "NODE_FILTERED_OUT",
        f"Node '{node_id}' is excluded under mode='{mode}' governance filters.",
        status_code=404,
    )
