"""Scientific evaluation metrics for Sprint 6A SDG & Policy Alignment benchmarks."""

from typing import Any

from sklearn.metrics import cohen_kappa_score, f1_score


def evaluate_alignment_matching(
    expected_ids: list[str],
    predicted_ids: list[str],
    *,
    k: int = 5,
    y_cls_true: list[str] | None = None,
    y_cls_pred: list[str] | None = None,
    dataset_source_type: str = "synthetic",
) -> dict[str, Any]:
    """Compute P@K, R@K, Alignment Classification Macro F1, and Cohen's Kappa."""
    top_k = predicted_ids[:k]
    gold_set = set(expected_ids)
    hits = [x for x in top_k if x in gold_set]
    p_at_k = len(hits) / k if k > 0 else 0.0
    r_at_k = len(hits) / len(gold_set) if gold_set else 0.0

    macro_f1 = (
        round(float(f1_score(y_cls_true, y_cls_pred, average="macro", zero_division=0)), 4)
        if y_cls_true and y_cls_pred
        else 0.0
    )
    kappa = (
        round(float(cohen_kappa_score(y_cls_true, y_cls_pred)), 4)
        if y_cls_true and y_cls_pred and len(set(y_cls_true)) > 1
        else None
    )

    return {
        "evaluation_scope": "synthetic_pipeline_evaluation"
        if dataset_source_type == "synthetic"
        else "expert_gold_evaluation",
        "k": k,
        "precision_at_k": round(p_at_k, 4),
        "recall_at_k": round(r_at_k, 4),
        "alignment_classification_macro_f1": macro_f1,
        "expert_agreement_cohens_kappa": kappa,
    }
