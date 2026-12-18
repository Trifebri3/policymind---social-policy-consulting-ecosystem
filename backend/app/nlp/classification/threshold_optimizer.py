"""Validation-set threshold optimization comparing global vs per-label thresholds."""

from dataclasses import dataclass

import numpy as np
from sklearn.metrics import f1_score

DEFAULT_CANDIDATE_THRESHOLDS = [round(0.20 + 0.05 * i, 2) for i in range(13)]  # 0.20 .. 0.80


@dataclass
class ThresholdOptimizationResult:
    """Per-label optimized thresholds, limitation notes, and global vs per-label validation F1."""

    per_label_thresholds: dict[str, float]
    notes: dict[str, str | None]
    best_global_threshold: float
    global_val_macro_f1: float
    per_label_val_macro_f1: float


def optimize_thresholds_on_validation(
    y_val_true: np.ndarray,
    y_val_scores: np.ndarray,
    label_names: list[str],
    default_threshold: float = 0.5,
    min_positive_support: int = 2,
) -> ThresholdOptimizationResult:
    """Select per-label and global thresholds on validation data only (never test data)."""
    per_label_thresholds: dict[str, float] = {}
    notes: dict[str, str | None] = {}

    for col_idx, label in enumerate(label_names):
        y_col = y_val_true[:, col_idx]
        positives = int(np.sum(y_col == 1))
        if positives < min_positive_support:
            per_label_thresholds[label] = default_threshold
            notes[label] = (
                f"Insufficient positive validation samples ({positives} < {min_positive_support}); "
                f"retaining default threshold {default_threshold}."
            )
            continue

        best_thr = default_threshold
        best_f1 = -1.0
        for thr in DEFAULT_CANDIDATE_THRESHOLDS:
            preds = (y_val_scores[:, col_idx] >= thr).astype(int)
            score = float(f1_score(y_col, preds, zero_division=0))
            if score > best_f1 or (score == best_f1 and abs(thr - default_threshold) < abs(best_thr - default_threshold)):
                best_f1 = score
                best_thr = thr

        per_label_thresholds[label] = best_thr
        notes[label] = None

    # Evaluate best global threshold on validation set for comparison
    best_global_thr = default_threshold
    best_global_macro = -1.0
    for thr in DEFAULT_CANDIDATE_THRESHOLDS:
        preds_global = (y_val_scores >= thr).astype(int)
        macro = float(f1_score(y_val_true, preds_global, average="macro", zero_division=0))
        if macro > best_global_macro:
            best_global_macro = macro
            best_global_thr = thr

    # Compute validation macro F1 using per-label thresholds
    per_label_preds = np.zeros_like(y_val_scores, dtype=int)
    for col_idx, label in enumerate(label_names):
        per_label_preds[:, col_idx] = (y_val_scores[:, col_idx] >= per_label_thresholds[label]).astype(int)
    per_label_macro = float(f1_score(y_val_true, per_label_preds, average="macro", zero_division=0))

    return ThresholdOptimizationResult(
        per_label_thresholds=per_label_thresholds,
        notes=notes,
        best_global_threshold=best_global_thr,
        global_val_macro_f1=round(best_global_macro, 4),
        per_label_val_macro_f1=round(per_label_macro, 4),
    )
