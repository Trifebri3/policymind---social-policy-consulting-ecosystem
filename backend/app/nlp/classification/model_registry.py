"""Versioned JSON-backed model registry for classification models."""

import json
from pathlib import Path

from app.schemas.nlp.classification import ModelListResponse, ModelMetadata


class ModelVersionExistsError(ValueError):
    """Raised when attempting to register a model version that already exists."""


class ModelNotFoundError(LookupError):
    """Raised when a requested model version or any trained model is not found."""


class ModelRegistry:
    """Manages versioned model metadata without silently overwriting existing versions."""

    def __init__(self, models_dir: Path) -> None:
        self._models_dir = models_dir
        self._registry_path = models_dir / "metadata" / "registry.json"

    def _read_all(self) -> list[ModelMetadata]:
        if not self._registry_path.exists():
            return []
        raw = json.loads(self._registry_path.read_text(encoding="utf-8"))
        return [ModelMetadata(**item) for item in raw]

    def _write_all(self, entries: list[ModelMetadata]) -> None:
        self._registry_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [entry.model_dump(mode="json") for entry in entries]
        self._registry_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def list_models(self) -> ModelListResponse:
        entries = self._read_all()
        latest = entries[-1].model_version if entries else None
        return ModelListResponse(models=entries, latest_version=latest)

    def register_model(self, metadata: ModelMetadata) -> ModelMetadata:
        entries = self._read_all()
        if any(e.model_version == metadata.model_version for e in entries):
            raise ModelVersionExistsError(
                f"Model version '{metadata.model_version}' already exists; refusing to overwrite."
            )
        entries.append(metadata)
        self._write_all(entries)
        return metadata

    def get_model(self, model_version: str | None = None) -> ModelMetadata:
        entries = self._read_all()
        if not entries:
            raise ModelNotFoundError("No trained classification model is registered yet.")
        if model_version is None:
            return entries[-1]
        for entry in entries:
            if entry.model_version == model_version:
                return entry
        raise ModelNotFoundError(f"Model version '{model_version}' not found.")

    def next_baseline_version(self) -> str:
        entries = self._read_all()
        existing = {e.model_version for e in entries}
        minor = 1
        while f"baseline-0.{minor}.0" in existing:
            minor += 1
        return f"baseline-0.{minor}.0"
