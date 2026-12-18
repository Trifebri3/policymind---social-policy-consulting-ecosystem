"""Multi-label evaluation metrics, latency measurement, and report persistence."""

import json
from pathlib import Path
import platform
import time
from typing import Any

import joblib
import numpy as np
import sklearn
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    hamming_loss,
    precision_recall_fscore_support,
)

from app.nlp.classification.model_trainer import TrainedArtifact, predict_scores_matrix
from app.schemas.nlp.classification import (
    ClassificationSample,
    EvaluationReport,
    PerLabelMetrics,
)


def evaluate_model(
    artifact: TrainedArtifact,
    test_samples: list[ClassificationSample],
    dataset_version: str,
    dataset_source_type: str,
    split_info: dict[str, int],
    random_seed: int,
    threshold_notes: dict[str, str | None] | None = None,
    global_threshold: float = 0.5,
) -> EvaluationReport:
    """Evaluate a trained multi-label classifier on the held-out test set."""
    texts = [s.text for s in test_samples]
    y_true = artifact.binarizer.transform([s.labels for s in test_samples])

    start = time.perf_counter()
    y_scores = predict_scores_matrix(artifact, texts)
    total_ms = (time.perf_counter() - start) * 1000.0
    avg_latency_ms = round(total_ms / max(1, len(texts)), 4)

    y_pred = np.zeros_like(y_scores, dtype=int)
    for idx, label in enumerate(artifact.label_names):
        thr = artifact.thresholds.get(label, global_threshold)
        y_pred[:, idx] = (y_scores[:, idx] >= thr).astype(int)

    y_pred_global = (y_scores >= global_threshold).astype(int)

    precisions, recalls, f1s, supports = precision_recall_fscore_support(
        y_true, y_pred, average=None, zero_division=0
    )

    per_label: list[PerLabelMetrics] = []
    notes_map = threshold_notes or {}
    for idx, label in enumerate(artifact.label_names):
        per_label.append(
            PerLabelMetrics(
                label=label,
                precision=round(float(precisions[idx]), 4),
                recall=round(float(recalls[idx]), 4),
                f1=round(float(f1s[idx]), 4),
                support=int(supports[idx]),
                optimized_threshold=artifact.thresholds.get(label, global_threshold),
                threshold_note=notes_map.get(label),
            )
        )

    macro_f1 = round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4)
    micro_f1 = round(float(f1_score(y_true, y_pred, average="micro", zero_division=0)), 4)
    weighted_f1 = round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4)
    h_loss = round(float(hamming_loss(y_true, y_pred)), 4)
    subset_acc = round(float(accuracy_score(y_true, y_pred)), 4)

    global_macro_f1 = round(float(f1_score(y_true, y_pred_global, average="macro", zero_division=0)), 4)
    global_micro_f1 = round(float(f1_score(y_true, y_pred_global, average="micro", zero_division=0)), 4)

    is_synthetic = dataset_source_type == "synthetic"
    eval_scope = "synthetic_pipeline_evaluation" if is_synthetic else "annotated_dataset_evaluation"
    limitations = [
        "One-vs-Rest logistic scores are uncalibrated and should not be interpreted as probabilities of truth."
    ]
    if is_synthetic:
        limitations.append(
            "Evaluated on synthetic unvalidated data; metrics verify pipeline behavior and must NOT be claimed as real-world performance."
        )

    return EvaluationReport(
        model_version=artifact.model_version,
        model_type=artifact.model_type,
        dataset_version=dataset_version,
        dataset_source_type=dataset_source_type,
        evaluation_scope=eval_scope,
        split_info=split_info,
        random_seed=random_seed,
        library_versions={
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
            "numpy": np.__version__,
            "joblib": joblib.__version__,
        },
        training_config=artifact.training_config,
        macro_f1=macro_f1,
        micro_f1=micro_f1,
        weighted_f1=weighted_f1,
        hamming_loss=h_loss,
        subset_accuracy=subset_acc,
        inference_latency_ms_avg=avg_latency_ms,
        global_threshold_comparison={
            "global_threshold": global_threshold,
            "global_macro_f1": global_macro_f1,
            "global_micro_f1": global_micro_f1,
            "optimized_macro_f1": macro_f1,
            "optimized_micro_f1": micro_f1,
        },
        per_label_metrics=per_label,
        limitations=limitations,
    )


def save_evaluation_report(report: EvaluationReport, path: Path) -> Path:
    """Persist evaluation report JSON to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return path


def load_evaluation_report(path: Path) -> EvaluationReport:
    """Load persisted evaluation report JSON."""
    return EvaluationReport(**json.loads(path.read_text(encoding="utf-8")))
