"""Evaluation utilities for Sprint 4B graph traversal, centrality, and community stability."""

from typing import Any

from app.schemas.nlp.graph_analytics import CommunityRequest
from app.services.graph.graph_repository import GraphRepository
from app.services.graph_analytics.community_service import run_community_detection


def evaluate_community_stability(
    repo: GraphRepository,
    resolutions: list[float] = [0.8, 1.0, 1.2],
    seed: int = 42,
) -> dict[str, Any]:
    """Compare community counts and modularity across resolution parameters."""
    runs = []
    for res in resolutions:
        out = run_community_detection(
            repo,
            CommunityRequest(algorithm="louvain", resolution=res, random_seed=seed),
        )
        runs.append(
            {
                "resolution": res,
                "community_count": out.community_count,
                "modularity": out.modularity,
                "execution_ms": out.execution_ms,
            }
        )
    return {
        "evaluation_type": "community_stability",
        "runs": runs,
        "note": "Community detection reflects graph topology only, not causal or semantic validity.",
    }
