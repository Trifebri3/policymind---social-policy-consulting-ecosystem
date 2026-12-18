"""Tests for bounded BFS/DFS traversal, direction handling, filters, and errors."""

import pytest

from app.schemas.nlp.graph_traversal import GraphFilterSpec, GraphTraverseRequest
from app.services.graph_analytics.graph_projection_service import GraphAnalyticsError
from app.services.graph_analytics.traversal_service import run_bounded_traversal


def test_bfs_and_dfs_bounded_traversal(graph_repo):
    bfs = run_bounded_traversal(
        graph_repo,
        GraphTraverseRequest(start_node_id="CAU-CLM", algorithm="bfs", max_hops=1, direction="outgoing"),
    )
    assert bfs.total_visited_nodes == 3  # CAU-CLM, CAU-WTR, ISS-FOD
    assert all(s.hop <= 1 for s in bfs.steps)

    dfs = run_bounded_traversal(
        graph_repo,
        GraphTraverseRequest(start_node_id="CAU-CLM", algorithm="dfs", max_hops=2, direction="outgoing", maximum_results=3),
    )
    assert len(dfs.steps) <= 3


def test_traversal_direction_filters_and_missing_node(graph_repo):
    incoming = run_bounded_traversal(
        graph_repo,
        GraphTraverseRequest(
            start_node_id="ISS-FOD",
            max_hops=1,
            direction="incoming",
            filters=GraphFilterSpec(relationship_types=["MITIGATES"]),
        ),
    )
    visited_ids = {s.node.id for s in incoming.steps}
    assert visited_ids == {"ISS-FOD", "PRG-IRR"}

    with pytest.raises(GraphAnalyticsError) as exc:
        run_bounded_traversal(graph_repo, GraphTraverseRequest(start_node_id="DOES-NOT-EXIST"))
    assert exc.value.status_code == 404
