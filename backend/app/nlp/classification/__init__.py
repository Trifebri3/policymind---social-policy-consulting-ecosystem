"""Multi-label issue classification module (Sprint 3B)."""

from app.nlp.classification.dataset_builder import (
    generate_synthetic_dataset,
    load_dataset,
    prepare_and_save_splits,
    split_dataset,
)
from app.nlp.classification.dataset_validator import validate_dataset
from app.nlp.classification.evaluator import evaluate_model
from app.nlp.classification.label_registry import (
    LabelRegistry,
    UnknownLabelError,
    get_default_label_registry,
)
from app.nlp.classification.model_predictor import predict_text
from app.nlp.classification.model_registry import ModelRegistry
from app.nlp.classification.model_trainer import train_baseline_model
from app.nlp.classification.service import ClassificationError, IssueClassificationService
from app.nlp.classification.text_vectorizer import TextVectorizer, VectorizerConfig
from app.nlp.classification.threshold_optimizer import optimize_thresholds_on_validation

__all__ = [
    "ClassificationError",
    "IssueClassificationService",
    "LabelRegistry",
    "ModelRegistry",
    "TextVectorizer",
    "UnknownLabelError",
    "VectorizerConfig",
    "evaluate_model",
    "generate_synthetic_dataset",
    "get_default_label_registry",
    "load_dataset",
    "optimize_thresholds_on_validation",
    "predict_text",
    "prepare_and_save_splits",
    "split_dataset",
    "train_baseline_model",
    "validate_dataset",
]
