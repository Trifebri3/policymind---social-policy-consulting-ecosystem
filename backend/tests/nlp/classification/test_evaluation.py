"""Tests for threshold optimization and multi-label evaluation metrics."""

import numpy as np

from app.nlp.classification.dataset_builder import generate_synthetic_dataset, split_dataset
from app.nlp.classification.evaluator import evaluate_model
from app.nlp.classification.label_registry import get_default_label_registry
from app.nlp.classification.model_trainer import predict_scores_matrix, train_baseline_model
from app.nlp.classification.text_vectorizer import VectorizerConfig
from app.nlp.classification.threshold_optimizer import optimize_thresholds_on_validation


def test_threshold_optimizer_handles_insufficient_positive_support():
    y_val_true = np.array(
        [
            [1, 0],
            [1, 0],
            [0, 1],  # Only 1 positive for second label
            [0, 0],
        ]
    )
    y_val_scores = np.array(
        [
            [0.8, 0.2],
            [0.7, 0.3],
            [0.1, 0.9],
            [0.2, 0.1],
        ]
    )
    res = optimize_thresholds_on_validation(
        y_val_true=y_val_true,
        y_val_scores=y_val_scores,
        label_names=["environment", "climate"],
        default_threshold=0.5,
        min_positive_support=2,
    )
    assert res.notes["environment"] is None
    assert res.per_label_thresholds["climate"] == 0.5
    assert "Insufficient positive validation samples" in (res.notes["climate"] or "")


def test_evaluation_computes_all_multilabel_metrics():
    registry = get_default_label_registry()
    samples = generate_synthetic_dataset(seed=42, samples_per_group=6)
    train, val, test = split_dataset(samples, seed=42)

    artifact = train_baseline_model(
        train_samples=train,
        registry=registry,
        model_version="baseline-eval-0.1",
        vectorizer_config=VectorizerConfig(),
        random_seed=42,
    )
    y_val_true = artifact.binarizer.transform([s.labels for s in val])
    y_val_scores = predict_scores_matrix(artifact, [s.text for s in val])
    opt = optimize_thresholds_on_validation(y_val_true, y_val_scores, artifact.label_names)
    artifact.thresholds = opt.per_label_thresholds

    report = evaluate_model(
        artifact=artifact,
        test_samples=test,
        dataset_version="synthetic-v0.1",
        dataset_source_type="synthetic",
        split_info={"train": len(train), "validation": len(val), "test": len(test)},
        random_seed=42,
        threshold_notes=opt.notes,
    )

    assert 0.0 <= report.macro_f1 <= 1.0
    assert 0.0 <= report.micro_f1 <= 1.0
    assert 0.0 <= report.weighted_f1 <= 1.0
    assert 0.0 <= report.hamming_loss <= 1.0
    assert 0.0 <= report.subset_accuracy <= 1.0
    assert report.inference_latency_ms_avg >= 0.0
    assert len(report.per_label_metrics) == 8
    assert report.evaluation_scope == "synthetic_pipeline_evaluation"
    assert any("synthetic" in lim.lower() for lim in report.limitations)
