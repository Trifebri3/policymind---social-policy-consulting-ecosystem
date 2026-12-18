"""Tests for shortest path, multi-hop path discovery, and disconnected graphs."""

from app.schemas.nlp.graph_traversal import GraphPathsRequest
from app.services.graph_analytics.path_service import find_multi_hop_paths


def test_shortest_and_multi_hop_paths_with_evidence_coverage(graph_repo):
    shortest = find_multi_hop_paths(
        graph_repo,
        GraphPathsRequest(start_node_id="CAU-CLM", end_node_id="ISS-FOD", max_hops=4, shortest_only=True),
    )
    assert shortest.paths_found == 1
    assert shortest.paths[0].path_length == 1  # Direct R-4 ASSOCIATED_WITH

    all_paths = find_multi_hop_paths(
        graph_repo,
        GraphPathsRequest(start_node_id="CAU-CLM", end_node_id="ISS-FOD", max_hops=4, shortest_only=False),
    )
    assert all_paths.paths_found == 2  # 1-hop direct + 3-hop CAU-CLM->CAU-WTR->IMP-YLD->ISS-FOD
    three_hop = next(p for p in all_paths.paths if p.path_length == 3)
    assert three_hop.evidence_coverage == 1.0
    assert three_hop.validation_coverage == 1.0
    assert three_hop.geographic_consistency == "consistent"


def test_disconnected_nodes_return_zero_paths(graph_repo):
    res = find_multi_hop_paths(
        graph_repo,
        GraphPathsRequest(start_node_id="CAU-CLM", end_node_id="ISS-ISO", max_hops=4),
    )
    assert res.paths_found == 0
    assert res.paths == []
