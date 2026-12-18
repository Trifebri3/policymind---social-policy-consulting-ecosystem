"""Tests for TF-IDF vectorization, baseline training, serialization, and model registry."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.nlp.classification.dataset_builder import generate_synthetic_dataset, split_dataset
from app.nlp.classification.label_registry import get_default_label_registry
from app.nlp.classification.model_registry import ModelRegistry, ModelVersionExistsError
from app.nlp.classification.model_trainer import (
    load_artifact,
    predict_scores_matrix,
    save_artifact,
    train_baseline_model,
)
from app.nlp.classification.text_vectorizer import TextVectorizer, VectorizerConfig
from app.schemas.nlp.classification import ModelMetadata


def test_vectorizer_requires_fit_before_transform():
    vec = TextVectorizer()
    with pytest.raises(RuntimeError):
        vec.transform(["test text"])

    x_train = vec.fit_transform(["degradasi lahan pertanian", "ketahanan pangan daerah"])
    assert vec.is_fitted is True
    assert x_train.shape[0] == 2
    x_test = vec.transform(["degradasi lahan dan kata baru yang tidak ada di vocab"])
    assert x_test.shape[1] == vec.vocabulary_size


def test_baseline_training_and_serialization_roundtrip(tmp_path: Path):
    registry = get_default_label_registry()
    samples = generate_synthetic_dataset(seed=42, samples_per_group=5)
    train, _, test = split_dataset(samples, seed=42)

    artifact = train_baseline_model(
        train_samples=train,
        registry=registry,
        model_version="baseline-test-0.1",
        vectorizer_config=VectorizerConfig(max_features=3000, ngram_min=1, ngram_max=2),
        random_seed=42,
    )

    saved_path = save_artifact(artifact, tmp_path / "model.joblib")
    assert saved_path.exists()
    loaded = load_artifact(saved_path)

    scores_orig = predict_scores_matrix(artifact, [test[0].text])
    scores_loaded = predict_scores_matrix(loaded, [test[0].text])
    assert scores_orig.shape == (1, 8)
    assert (scores_orig == scores_loaded).all()


def test_model_registry_prevents_silent_overwrite(tmp_path: Path):
    reg = ModelRegistry(tmp_path)
    meta = ModelMetadata(
        model_id="CLS-MDL-001",
        model_type="tfidf_ovr_logreg",
        model_version="baseline-0.1.0",
        training_dataset_version="synthetic-v0.1",
        training_timestamp=datetime.now(UTC),
        label_registry_version="1.0.0",
        vectorizer_config={"max_features": 5000},
        thresholds={"environment": 0.5},
        metrics={"macro_f1": 0.8},
        artifact_location="baseline/baseline-0.1.0/model.joblib",
    )
    reg.register_model(meta)
    assert reg.get_model("baseline-0.1.0").model_id == "CLS-MDL-001"

    with pytest.raises(ModelVersionExistsError):
        reg.register_model(meta)
