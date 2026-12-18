"""Integration tests for all Sprint 4B Graph Analytics & Exploration API endpoints."""

from fastapi.testclient import TestClient


def test_api_graph_analytics_endpoints(analytics_client: TestClient):
    # 1. POST /graph/traverse
    trav = analytics_client.post(
        "/api/v1/graph/traverse",
        json={"start_node_id": "ISS-FOD", "max_hops": 2, "direction": "both"},
    )
    assert trav.status_code == 200
    assert trav.json()["total_visited_nodes"] >= 3

    # 2. POST /graph/paths
    paths = analytics_client.post(
        "/api/v1/graph/paths",
        json={"start_node_id": "CAU-CLM", "end_node_id": "ISS-FOD", "max_hops": 4},
    )
    assert paths.status_code == 200
    assert paths.json()["paths_found"] == 2

    # 3. GET /graph/nodes/{id}/centrality
    node_c = analytics_client.get("/api/v1/graph/nodes/ISS-FOD/centrality")
    assert node_c.status_code == 200
    assert node_c.json()["node_id"] == "ISS-FOD"

    # 4. POST /graph/analytics/centrality
    cent = analytics_client.post(
        "/api/v1/graph/analytics/centrality",
        json={"scope": {"domain": "multi_domain"}, "algorithms": ["degree", "betweenness", "closeness", "pagerank"]},
    )
    assert cent.status_code == 200
    assert cent.json()["node_count"] == 7

    # 5. POST /graph/analytics/communities
    comm = analytics_client.post(
        "/api/v1/graph/analytics/communities",
        json={"scope": {"domain": "multi_domain"}, "algorithm": "louvain"},
    )
    assert comm.status_code == 200
    assert comm.json()["community_count"] >= 1

    # 6. POST /graph/explore
    exp = analytics_client.post(
        "/api/v1/graph/explore",
        json={"filters": {"mode": "exploration"}, "limit": 50},
    )
    assert exp.status_code == 200
    assert exp.json()["node_count"] == 8

    # 7. GET /graph/analytics/overview
    ov = analytics_client.get("/api/v1/graph/analytics/overview")
    assert ov.status_code == 200
    assert ov.json()["node_count"] == 9

    # 8. GET /graph/visualization/{id}
    vis = analytics_client.get("/api/v1/graph/visualization/ISS-FOD")
    assert vis.status_code == 200
    assert len(vis.json()["nodes"]) >= 4
