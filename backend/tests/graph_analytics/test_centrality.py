"""Tests for Degree, Betweenness, Closeness, and PageRank centrality metrics."""

from app.schemas.nlp.graph_analytics import CentralityRequest, ProjectionScope
from app.services.graph_analytics.centrality_service import run_centrality_analysis


def test_four_centrality_metrics_on_deterministic_graph(graph_repo):
    res = run_centrality_analysis(
        graph_repo,
        CentralityRequest(
            scope=ProjectionScope(mode="decision_support", directed=True),
            algorithms=["degree", "betweenness", "closeness", "pagerank"],
        ),
    )
    assert res.node_count == 7  # excludes unvalidated CAU-UNV and synthetic ISS-SYN
    assert len(res.results) == 7
    for item in res.results:
        assert item.degree is not None and 0.0 <= item.degree <= 1.0
        assert item.betweenness is not None and 0.0 <= item.betweenness <= 1.0
        assert item.closeness is not None and 0.0 <= item.closeness <= 1.0
        assert item.pagerank is not None and item.pagerank > 0.0
