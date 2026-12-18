"""Cytoscape.js-compatible Graph Visualization & Overview service."""

from collections import Counter

import networkx as nx

from app.infrastructure.graph_analytics.networkx_adapter import build_nx_graph
from app.schemas.nlp.graph_analytics import AnalyticsOverviewResponse
from app.schemas.nlp.graph_traversal import GraphFilterSpec
from app.schemas.nlp.graph_visualization import (
    CytoscapeEdge,
    CytoscapeEdgeData,
    CytoscapeNode,
    CytoscapeNodeData,
    GraphVisualizationResponse,
)
from app.services.graph.graph_repository import GraphRepository
from app.services.graph_analytics.graph_filter_service import (
    APPROVED_VALIDATION_STATUSES,
    node_matches_filter,
    relationship_matches_filter,
)
from app.services.graph_analytics.graph_projection_service import GraphAnalyticsError


def build_visualization_subgraph(
    repo: GraphRepository,
    center_node_id: str,
    mode: str = "decision_support",
    limit: int = 50,
) -> GraphVisualizationResponse:
    """Build Cytoscape.js nodes/edges around center_node_id respecting governance mode."""
    center = repo.get_node(center_node_id)
    if center is None:
        raise GraphAnalyticsError("GRAPH_NODE_NOT_FOUND", f"Node '{center_node_id}' not found.", 404)

    spec = GraphFilterSpec(mode=mode)  # type: ignore[arg-type]
    _, raw_neighbors, raw_rels = repo.get_neighborhood(center_node_id)

    nodes_map = {center.id: center}
    for n in raw_neighbors:
        if node_matches_filter(n, spec) and len(nodes_map) < limit:
            nodes_map[n.id] = n

    filtered_rels = [
        r for r in raw_rels
        if r.source_node_id in nodes_map
        and r.target_node_id in nodes_map
        and relationship_matches_filter(r, spec)
    ][:limit]

    cy_nodes = [
        CytoscapeNode(
            data=CytoscapeNodeData(
                id=n.id,
                label=n.canonical_name,
                type=n.node_type,
                domain=n.domain,
                validation_status=n.validation_status,
                source_type=n.source_type,
            )
        )
        for n in nodes_map.values()
    ]
    cy_edges = [
        CytoscapeEdge(
            data=CytoscapeEdgeData(
                id=r.relationship_id,
                source=r.source_node_id,
                target=r.target_node_id,
                type=r.relationship_type,
                validation_status=r.validation_status,
                causal_status=r.causal_status,
                has_evidence=bool(r.evidence_id),
                evidence_id=r.evidence_id,
                document_id=r.document_id,
            )
        )
        for r in filtered_rels
    ]

    return GraphVisualizationResponse(
        center_node_id=center_node_id,
        nodes=cy_nodes,
        edges=cy_edges,
        provenance_summary={
            "mode": mode,
            "evidence_backed_edges": sum(1 for r in filtered_rels if r.evidence_id),
            "approved_edges": sum(1 for r in filtered_rels if r.validation_status in APPROVED_VALIDATION_STATUSES),
            "distinct_documents": sorted({r.document_id for r in filtered_rels if r.document_id}),
        },
    )


def get_analytics_overview(repo: GraphRepository) -> AnalyticsOverviewResponse:
    """Compute network-level overview statistics."""
    nodes, _ = repo.list_nodes(page=1, page_size=1000)
    rels, _ = repo.list_relationships(page=1, page_size=2000)
    g = build_nx_graph(nodes, rels, directed=False)

    return AnalyticsOverviewResponse(
        node_count=len(nodes),
        relationship_count=len(rels),
        nodes_by_type=dict(Counter(n.node_type for n in nodes)),
        relationships_by_type=dict(Counter(r.relationship_type for r in rels)),
        approved_relationships_count=sum(1 for r in rels if r.validation_status in APPROVED_VALIDATION_STATUSES),
        with_evidence_count=sum(1 for r in rels if r.evidence_id),
        connected_components_count=nx.number_connected_components(g) if len(nodes) > 0 else 0,
    )
