"""High-level Issue Classification Service coordinating training, evaluation, and prediction."""

from datetime import UTC, datetime
from pathlib import Path
import uuid

from app.core.config import Settings
from app.core.logging import get_logger
from app.nlp.classification.dataset_builder import (
    SYNTHETIC_DATASET_VERSION,
    generate_synthetic_dataset,
    load_dataset,
    prepare_and_save_splits,
)
from app.nlp.classification.dataset_validator import validate_dataset
from app.nlp.classification.evaluator import (
    evaluate_model,
    load_evaluation_report,
    save_evaluation_report,
)
from app.nlp.classification.label_registry import LabelRegistry, get_default_label_registry
from app.nlp.classification.model_predictor import predict_text
from app.nlp.classification.model_registry import (
    ModelNotFoundError,
    ModelRegistry,
    ModelVersionExistsError,
)
from app.nlp.classification.model_trainer import (
    load_artifact,
    predict_scores_matrix,
    save_artifact,
    train_baseline_model,
)
from app.nlp.classification.text_vectorizer import VectorizerConfig
from app.nlp.classification.threshold_optimizer import optimize_thresholds_on_validation
from app.schemas.nlp.classification import (
    EvaluationReport,
    LabelRegistryResponse,
    ModelListResponse,
    ModelMetadata,
    PredictRequest,
    PredictResponse,
    TrainRequest,
    TrainResponse,
)

logger = get_logger("policymind.nlp.classification")


class ClassificationError(Exception):
    """Structured error raised by IssueClassificationService."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


class IssueClassificationService:
    """Service layer for Sprint 3B multi-label issue classification."""

    def __init__(
        self,
        settings: Settings,
        label_registry: LabelRegistry | None = None,
    ) -> None:
        self._settings = settings
        self._label_registry = label_registry or get_default_label_registry()
        self._data_dir = Path(settings.classification_data_dir)
        self._models_dir = Path(settings.classification_models_dir)
        self._model_registry = ModelRegistry(self._models_dir)

    def get_labels(self) -> LabelRegistryResponse:
        """Return registered development issue domains."""
        return self._label_registry.to_response()

    def list_models(self) -> ModelListResponse:
        """Return all registered classification models."""
        return self._model_registry.list_models()

    def train_baseline(self, request: TrainRequest) -> TrainResponse:
        """Execute reproducible baseline training, validation-set threshold tuning, and test evaluation."""
        if request.ngram_min > request.ngram_max:
            raise ClassificationError(
                "INVALID_NGRAM_RANGE",
                "ngram_min cannot be greater than ngram_max.",
                status_code=400,
            )

        model_version = request.model_version or self._model_registry.next_baseline_version()
        try:
            # Check version uniqueness before doing expensive work
            existing = self._model_registry.list_models()
            if any(m.model_version == model_version for m in existing.models):
                raise ModelVersionExistsError(f"Model version '{model_version}' already exists.")
        except ModelVersionExistsError as exc:
            raise ClassificationError("MODEL_VERSION_EXISTS", str(exc), status_code=409) from exc

        if request.dataset_path:
            ds_path = Path(request.dataset_path)
            if not ds_path.exists():
                raise ClassificationError("DATASET_NOT_FOUND", f"Dataset file '{request.dataset_path}' not found.", 404)
            raw_samples = load_dataset(ds_path)
            dataset_version = ds_path.stem
        else:
            raw_samples = generate_synthetic_dataset(seed=request.random_seed)
            dataset_version = SYNTHETIC_DATASET_VERSION

        usable_samples, dataset_report = validate_dataset(
            raw_samples,
            registry=self._label_registry,
            dataset_version=dataset_version,
        )
        if not dataset_report.is_valid or len(usable_samples) < 10:
            raise ClassificationError(
                "INSUFFICIENT_DATASET",
                f"Usable samples ({len(usable_samples)}) insufficient for reproducible train/val/test training.",
                status_code=400,
            )

        train_samples, val_samples, test_samples = prepare_and_save_splits(
            data_dir=self._data_dir,
            samples=usable_samples,
            seed=request.random_seed,
        )

        vec_config = VectorizerConfig(
            max_features=request.max_features,
            ngram_min=request.ngram_min,
            ngram_max=request.ngram_max,
        )
        artifact = train_baseline_model(
            train_samples=train_samples,
            registry=self._label_registry,
            model_version=model_version,
            vectorizer_config=vec_config,
            random_seed=request.random_seed,
            class_weight=request.class_weight,
            c_value=request.c_value,
        )

        threshold_notes: dict[str, str | None] = {}
        if request.optimize_thresholds and val_samples:
            y_val_true = artifact.binarizer.transform([s.labels for s in val_samples])
            y_val_scores = predict_scores_matrix(artifact, [s.text for s in val_samples])
            opt_res = optimize_thresholds_on_validation(
                y_val_true=y_val_true,
                y_val_scores=y_val_scores,
                label_names=artifact.label_names,
                default_threshold=self._settings.classification_default_threshold,
            )
            artifact.thresholds = opt_res.per_label_thresholds
            threshold_notes = opt_res.notes

        eval_report = evaluate_model(
            artifact=artifact,
            test_samples=test_samples,
            dataset_version=dataset_version,
            dataset_source_type=dataset_report.source_type,
            split_info={
                "train": len(train_samples),
                "validation": len(val_samples),
                "test": len(test_samples),
            },
            random_seed=request.random_seed,
            threshold_notes=threshold_notes,
            global_threshold=self._settings.classification_default_threshold,
        )

        version_dir = self._models_dir / "baseline" / model_version
        artifact_path = save_artifact(artifact, version_dir / "model.joblib")
        save_evaluation_report(eval_report, version_dir / "evaluation.json")

        # Store relative artifact reference (never expose absolute server filesystem roots if avoidable)
        rel_artifact = f"baseline/{model_version}/model.joblib"
        metadata = ModelMetadata(
            model_id=f"CLS-MDL-{uuid.uuid4().hex[:8].upper()}",
            model_type=artifact.model_type,
            model_version=model_version,
            training_dataset_version=dataset_version,
            training_timestamp=datetime.now(UTC),
            label_registry_version=self._label_registry.version,
            vectorizer_config=vec_config.to_dict(),
            thresholds=artifact.thresholds,
            metrics={
                "macro_f1": eval_report.macro_f1,
                "micro_f1": eval_report.micro_f1,
                "weighted_f1": eval_report.weighted_f1,
                "hamming_loss": eval_report.hamming_loss,
                "subset_accuracy": eval_report.subset_accuracy,
            },
            artifact_location=rel_artifact,
            validation_status="unvalidated",
            source_type=dataset_report.source_type,
        )
        self._model_registry.register_model(metadata)
        logger.info(
            "Trained classification model %s (macro_f1=%.4f, micro_f1=%.4f, artifact=%s)",
            model_version,
            eval_report.macro_f1,
            eval_report.micro_f1,
            artifact_path.name,
        )

        return TrainResponse(
            model=metadata,
            evaluation=eval_report,
            dataset_report=dataset_report,
        )

    def predict(self, request: PredictRequest) -> PredictResponse:
        """Classify text into zero or more development issue domains."""
        if not request.text or not request.text.strip():
            raise ClassificationError("EMPTY_TEXT", "Input text cannot be empty or whitespace-only.", 400)

        try:
            model_meta = self._model_registry.get_model(request.model_version)
        except ModelNotFoundError as exc:
            raise ClassificationError("MODEL_NOT_FOUND", str(exc), 404) from exc

        artifact_path = self._models_dir / model_meta.artifact_location
        if not artifact_path.exists():
            raise ClassificationError(
                "MODEL_ARTIFACT_MISSING",
                f"Artifact for model version '{model_meta.model_version}' is missing.",
                status_code=500,
            )

        artifact = load_artifact(artifact_path)
        return predict_text(
            artifact=artifact,
            text=request.text,
            registry=self._label_registry,
            text_id=request.text_id,
            threshold_overrides=request.thresholds,
            source_type=model_meta.source_type,
            validation_status=model_meta.validation_status,
        )

    def get_evaluation(self, model_version: str | None = None) -> EvaluationReport:
        """Retrieve evaluation report for the specified or latest trained model."""
        try:
            model_meta = self._model_registry.get_model(model_version)
        except ModelNotFoundError as exc:
            raise ClassificationError("MODEL_NOT_FOUND", str(exc), 404) from exc

        eval_path = self._models_dir / "baseline" / model_meta.model_version / "evaluation.json"
        if not eval_path.exists():
            raise ClassificationError(
                "EVALUATION_NOT_FOUND",
                f"Evaluation report for model '{model_meta.model_version}' not found.",
                status_code=404,
            )
        return load_evaluation_report(eval_path)
