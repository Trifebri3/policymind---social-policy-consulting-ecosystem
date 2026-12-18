"""Pydantic schemas for Sprint 3B Multi-Label Issue Classification Engine."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class LabelDefinition(BaseModel):
    """Single development issue domain definition."""

    name: str
    code: str
    description: str


class LabelRegistryResponse(BaseModel):
    """Versioned label registry response."""

    version: str
    labels: list[LabelDefinition]


class ClassificationSample(BaseModel):
    """Supervised multi-label classification sample."""

    sample_id: str
    text: str
    labels: list[str]
    language: str = Field(default="unknown")
    source_document_id: str | None = None
    source_type: str = Field(default="synthetic")
    annotation_status: str = Field(default="unvalidated")


class DatasetValidationReport(BaseModel):
    """Validation and distribution audit report for a classification dataset."""

    dataset_version: str
    source_type: str
    total_samples: int
    usable_samples: int
    missing_text_count: int
    empty_text_count: int
    invalid_label_count: int
    empty_label_count: int
    duplicate_count: int
    invalid_language_count: int
    language_distribution: dict[str, int]
    label_distribution: dict[str, int]
    imbalance_ratio: float | None = None
    warnings: list[str] = Field(default_factory=list)
    is_valid: bool


class LabelScore(BaseModel):
    """Prediction score and threshold decision for one issue domain."""

    label: str
    code: str
    score: float
    threshold: float
    predicted: bool


class PredictRequest(BaseModel):
    """Request payload for multi-label issue classification."""

    text: str = Field(..., min_length=1)
    text_id: str | None = Field(default=None, max_length=64)
    model_version: str | None = Field(default=None, max_length=64)
    thresholds: dict[str, float] | None = Field(default=None)


class PredictResponse(BaseModel):
    """Structured multi-label prediction output."""

    text_id: str
    language: str
    language_confidence: float | None = None
    predictions: list[LabelScore]
    predicted_labels: list[str]
    model_version: str
    source_type: str
    validation_status: str
    score_note: str = Field(
        default="Scores are uncalibrated One-vs-Rest logistic outputs, not probabilities of truth."
    )
    inference_latency_ms: float


class TrainRequest(BaseModel):
    """Explicit, reproducible baseline training request."""

    dataset_path: str | None = Field(default=None)
    model_version: str | None = Field(default=None, max_length=64)
    random_seed: int = Field(default=42, ge=0)
    max_features: int = Field(default=5000, ge=100, le=100000)
    ngram_min: int = Field(default=1, ge=1, le=3)
    ngram_max: int = Field(default=2, ge=1, le=3)
    class_weight: Literal["balanced", "none"] = Field(default="balanced")
    c_value: float = Field(default=1.0, gt=0.0, le=100.0)
    optimize_thresholds: bool = Field(default=True)


class PerLabelMetrics(BaseModel):
    """Evaluation metrics and threshold details for one domain."""

    label: str
    precision: float
    recall: float
    f1: float
    support: int
    optimized_threshold: float
    threshold_note: str | None = None


class EvaluationReport(BaseModel):
    """Persisted evaluation report distinguishing synthetic vs real-world evaluation."""

    model_version: str
    model_type: str
    dataset_version: str
    dataset_source_type: str
    evaluation_scope: str
    split_info: dict[str, int]
    random_seed: int
    library_versions: dict[str, str]
    training_config: dict[str, Any]
    macro_f1: float
    micro_f1: float
    weighted_f1: float
    hamming_loss: float
    subset_accuracy: float
    inference_latency_ms_avg: float
    global_threshold_comparison: dict[str, float]
    per_label_metrics: list[PerLabelMetrics]
    limitations: list[str] = Field(default_factory=list)


class ModelMetadata(BaseModel):
    """Versioned model registry entry."""

    model_id: str
    model_type: str
    model_version: str
    training_dataset_version: str
    training_timestamp: datetime
    label_registry_version: str
    vectorizer_config: dict[str, Any]
    thresholds: dict[str, float]
    metrics: dict[str, float]
    artifact_location: str
    validation_status: str = Field(default="unvalidated")
    source_type: str = Field(default="synthetic")


class ModelListResponse(BaseModel):
    """List of registered classification models."""

    models: list[ModelMetadata]
    latest_version: str | None = None


class TrainResponse(BaseModel):
    """Response returned after completing a reproducible training run."""

    model: ModelMetadata
    evaluation: EvaluationReport
    dataset_report: DatasetValidationReport
