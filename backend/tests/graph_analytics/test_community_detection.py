"""Tests for Louvain, Label Propagation, Leiden fallback, and community stability."""

from app.schemas.nlp.graph_analytics import CommunityRequest, ProjectionScope
from app.services.graph_analytics.community_service import run_community_detection
from app.services.graph_analytics.evaluation import evaluate_community_stability


def test_louvain_label_propagation_and_leiden_fallback(graph_repo):
    louvain = run_community_detection(
        graph_repo,
        CommunityRequest(scope=ProjectionScope(mode="decision_support"), algorithm="louvain", random_seed=42),
    )
    assert louvain.community_count >= 1
    assert louvain.modularity is not None
    assert all(c.auto_suggested_label.startswith("[auto-suggested]") for c in louvain.communities)

    lp = run_community_detection(
        graph_repo,
        CommunityRequest(scope=ProjectionScope(mode="decision_support"), algorithm="label_propagation"),
    )
    assert lp.community_count >= 1

    leiden = run_community_detection(
        graph_repo,
        CommunityRequest(scope=ProjectionScope(mode="decision_support"), algorithm="leiden"),
    )
    if leiden.fallback_used:
        assert any("leidenalg" in w for w in leiden.warnings)

    stab = evaluate_community_stability(graph_repo)
    assert len(stab["runs"]) == 3
