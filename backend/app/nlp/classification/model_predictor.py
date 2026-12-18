"""Multi-label issue predictor with language detection and threshold calibration."""

import time
import uuid

from app.nlp.classification.label_registry import LabelRegistry
from app.nlp.classification.model_trainer import TrainedArtifact, predict_scores_matrix
from app.nlp.preprocessing.language_detector import detect_language
from app.nlp.preprocessing.normalizer import normalize_text
from app.schemas.nlp.classification import LabelScore, PredictResponse


def predict_text(
    artifact: TrainedArtifact,
    text: str,
    registry: LabelRegistry,
    text_id: str | None = None,
    threshold_overrides: dict[str, float] | None = None,
    source_type: str = "synthetic",
    validation_status: str = "unvalidated",
) -> PredictResponse:
    """Predict multi-label development issues for a single text input."""
    if not text or not text.strip():
        raise ValueError("Input text cannot be empty or whitespace-only.")

    cleaned_text = normalize_text(text)
    lang_result = detect_language(cleaned_text)

    start = time.perf_counter()
    scores_row = predict_scores_matrix(artifact, [cleaned_text])[0]
    latency_ms = round((time.perf_counter() - start) * 1000.0, 4)

    overrides = threshold_overrides or {}
    predictions: list[LabelScore] = []
    predicted_labels: list[str] = []

    for idx, label_name in enumerate(artifact.label_names):
        score = round(float(scores_row[idx]), 4)
        threshold = float(overrides.get(label_name, artifact.thresholds.get(label_name, 0.5)))
        is_predicted = score >= threshold
        label_def = registry.get(label_name)
        code = label_def.code if label_def else label_name[:3].upper()

        predictions.append(
            LabelScore(
                label=label_name,
                code=code,
                score=score,
                threshold=threshold,
                predicted=is_predicted,
            )
        )
        if is_predicted:
            predicted_labels.append(label_name)

    resolved_id = text_id or f"TXT-{uuid.uuid4().hex[:8].upper()}"
    return PredictResponse(
        text_id=resolved_id,
        language=lang_result.language,
        language_confidence=lang_result.confidence,
        predictions=predictions,
        predicted_labels=predicted_labels,
        model_version=artifact.model_version,
        source_type=source_type,
        validation_status=validation_status,
        inference_latency_ms=latency_ms,
    )
