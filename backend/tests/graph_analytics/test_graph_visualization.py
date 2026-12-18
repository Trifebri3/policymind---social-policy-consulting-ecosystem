"""Tests for Cytoscape.js Graph Visualization API formatting."""

from app.services.graph_analytics.visualization_service import build_visualization_subgraph


def test_cytoscape_visualization_format(graph_repo):
    vis = build_visualization_subgraph(graph_repo, center_node_id="ISS-FOD", mode="decision_support")
    assert vis.center_node_id == "ISS-FOD"
    assert len(vis.nodes) >= 4
    assert len(vis.edges) >= 3
    assert all(e.data.validation_status == "approved" for e in vis.edges)
    assert vis.provenance_summary["approved_edges"] == len(vis.edges)
