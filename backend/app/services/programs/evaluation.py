"""Scientific evaluation metrics for Sprint 7A Program Matching & Duplicate Detection."""

from typing import Any


def evaluate_program_retrieval(
    expected_program_ids: set[str],
    predicted_program_ids: list[str],
    *,
    k: int = 5,
    dataset_source_type: str = "synthetic",
) -> dict[str, Any]:
    """Compute Precision@K and Recall@K for program matching against expert-annotated ground truth."""
    top_k = predicted_program_ids[:k]
    hits = [pid for pid in top_k if pid in expected_program_ids]
    p_at_k = len(hits) / k if k > 0 else 0.0
    r_at_k = len(hits) / len(expected_program_ids) if expected_program_ids else 0.0
    return {
        "evaluation_scope": "synthetic_pipeline_evaluation"
        if dataset_source_type == "synthetic"
        else "expert_gold_evaluation",
        "k": k,
        "precision_at_k": round(p_at_k, 4),
        "recall_at_k": round(r_at_k, 4),
    }
