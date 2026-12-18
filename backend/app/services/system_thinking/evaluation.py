"""Scientific evaluation metrics for System Thinking variable, polarity, and loop benchmarks."""

from typing import Any

from sklearn.metrics import accuracy_score, cohen_kappa_score, f1_score, precision_recall_fscore_support


def evaluate_polarity_predictions(
    y_true: list[str],
    y_pred: list[str],
    *,
    dataset_source_type: str = "synthetic",
) -> dict[str, Any]:
    """Compute Accuracy and Macro F1 for relationship polarity classification."""
    if not y_true:
        return {"accuracy": 0.0, "macro_f1": 0.0, "dataset_source_type": dataset_source_type}
    return {
        "evaluation_scope": "synthetic_pipeline_evaluation"
        if dataset_source_type == "synthetic"
        else "expert_gold_evaluation",
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
    }


def evaluate_loop_detection_and_classification(
    expected_cycle_keys: set[tuple[str, ...]],
    predicted_cycle_keys: set[tuple[str, ...]],
    loop_type_true: list[str],
    loop_type_pred: list[str],
    *,
    dataset_source_type: str = "synthetic",
) -> dict[str, Any]:
    """Compute loop detection Precision/Recall and R/B classification accuracy + expert agreement."""
    tp = len(expected_cycle_keys & predicted_cycle_keys)
    precision = tp / len(predicted_cycle_keys) if predicted_cycle_keys else (1.0 if not expected_cycle_keys else 0.0)
    recall = tp / len(expected_cycle_keys) if expected_cycle_keys else 1.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    cls_acc = float(accuracy_score(loop_type_true, loop_type_pred)) if loop_type_true else 0.0
    kappa = (
        round(float(cohen_kappa_score(loop_type_true, loop_type_pred)), 4)
        if len(set(loop_type_true)) > 1
        else None
    )

    return {
        "evaluation_scope": "synthetic_pipeline_evaluation"
        if dataset_source_type == "synthetic"
        else "expert_gold_evaluation",
        "loop_precision": round(precision, 4),
        "loop_recall": round(recall, 4),
        "loop_f1": round(f1, 4),
        "classification_accuracy": round(cls_acc, 4),
        "expert_agreement_cohens_kappa": kappa,
    }


def evaluate_set_extraction(
    expected_items: set[str],
    predicted_items: set[str],
) -> dict[str, float]:
    """Compute Precision, Recall, F1 for variable or relationship set extraction."""
    tp = len(expected_items & predicted_items)
    p = tp / len(predicted_items) if predicted_items else (1.0 if not expected_items else 0.0)
    r = tp / len(expected_items) if expected_items else 1.0
    f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
    return {"precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4)}
