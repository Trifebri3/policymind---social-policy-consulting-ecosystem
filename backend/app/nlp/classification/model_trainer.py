"""Baseline One-vs-Rest Logistic Regression trainer and artifact serialization."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.preprocessing import MultiLabelBinarizer

from app.nlp.classification.label_registry import LabelRegistry
from app.nlp.classification.text_vectorizer import TextVectorizer, VectorizerConfig
from app.schemas.nlp.classification import ClassificationSample


@dataclass
class TrainedArtifact:
    """In-memory bundle of fitted vectorizer, One-vs-Rest classifier, label binarizer, and thresholds."""

    model_version: str
    model_type: str
    label_names: list[str]
    label_registry_version: str
    vectorizer: TextVectorizer
    classifier: OneVsRestClassifier
    binarizer: MultiLabelBinarizer
    thresholds: dict[str, float]
    training_config: dict[str, Any]


def train_baseline_model(
    train_samples: list[ClassificationSample],
    registry: LabelRegistry,
    model_version: str,
    vectorizer_config: VectorizerConfig,
    random_seed: int = 42,
    class_weight: str | None = "balanced",
    c_value: float = 1.0,
) -> TrainedArtifact:
    """Train a reproducible TF-IDF + One-vs-Rest LogisticRegression baseline on training samples only."""
    texts = [s.text for s in train_samples]
    label_lists = [s.labels for s in train_samples]

    mlb = MultiLabelBinarizer(classes=registry.label_names)
    y_train = mlb.fit_transform(label_lists)

    vectorizer = TextVectorizer(config=vectorizer_config)
    x_train = vectorizer.fit_transform(texts)

    resolved_cw = None if class_weight in (None, "none") else class_weight
    base_estimator = LogisticRegression(
        C=c_value,
        class_weight=resolved_cw,
        max_iter=1000,
        random_state=random_seed,
        solver="liblinear",
    )
    classifier = OneVsRestClassifier(base_estimator)
    classifier.fit(x_train, y_train)

    default_thresholds = {label: 0.5 for label in registry.label_names}

    return TrainedArtifact(
        model_version=model_version,
        model_type="tfidf_ovr_logreg",
        label_names=list(registry.label_names),
        label_registry_version=registry.version,
        vectorizer=vectorizer,
        classifier=classifier,
        binarizer=mlb,
        thresholds=default_thresholds,
        training_config={
            "random_seed": random_seed,
            "class_weight": resolved_cw,
            "c_value": c_value,
            "vectorizer": vectorizer_config.to_dict(),
            "vocabulary_size": vectorizer.vocabulary_size,
        },
    )


def predict_scores_matrix(artifact: TrainedArtifact, texts: list[str]) -> np.ndarray:
    """Compute uncalibrated One-vs-Rest logistic scores (shape: n_samples x n_labels)."""
    x = artifact.vectorizer.transform(texts)
    return np.asarray(artifact.classifier.predict_proba(x), dtype=float)


def save_artifact(artifact: TrainedArtifact, artifact_path: Path) -> Path:
    """Serialize fitted vectorizer, classifier, binarizer, and thresholds together."""
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, artifact_path)
    return artifact_path


def load_artifact(artifact_path: Path) -> TrainedArtifact:
    """Load a serialized TrainedArtifact from disk."""
    return joblib.load(artifact_path)
