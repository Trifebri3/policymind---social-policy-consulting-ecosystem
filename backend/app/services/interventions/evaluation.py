"""Scientific evaluation metrics for Sprint 6B Intervention Design benchmarks."""

from typing import Any


def evaluate_intervention_points(
    expected_point_names: set[str],
    predicted_point_names: list[str],
    *,
    k: int = 5,
    dataset_source_type: str = "synthetic",
) -> dict[str, Any]:
    """Compute Precision@K and Recall@K for intervention point identification."""
    top_k = [p.lower() for p in predicted_point_names[:k]]
    gold = {e.lower() for e in expected_point_names}
    hits = [p for p in top_k if any(g in p or p in g for g in gold)]
    p_at_k = len(hits) / k if k > 0 else 0.0
    r_at_k = len(hits) / len(gold) if gold else 0.0
    return {
        "evaluation_scope": "synthetic_pipeline_evaluation"
        if dataset_source_type == "synthetic"
        else "expert_gold_evaluation",
        "k": k,
        "precision_at_k": round(p_at_k, 4),
        "recall_at_k": round(r_at_k, 4),
    }
