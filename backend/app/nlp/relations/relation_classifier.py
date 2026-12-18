"""Modular statistical relation classification interface (future XLM-R experiments)."""

from abc import ABC, abstractmethod
from typing import Any

from app.schemas.nlp.entity import EntityRecordSchema


class StatisticalRelationClassifierInterface(ABC):
    """Abstract interface for ML/Transformer relation classification models."""

    @abstractmethod
    def status(self, language: str) -> dict[str, Any]:
        """Report model availability, training state, and limitations."""

    @abstractmethod
    def classify(
        self,
        sentence_text: str,
        subject_entity: EntityRecordSchema,
        object_entity: EntityRecordSchema,
        entity_types: tuple[str, str],
        context: str | None = None,
    ) -> dict[str, Any] | None:
        """Classify relation between subject and object if a trained model is available."""


class XLMRRelationClassifierStub(StatisticalRelationClassifierInterface):
    """Placeholder interface for future fine-tuned XLM-R relation classification."""

    def status(self, language: str) -> dict[str, Any]:
        return {
            "backend": "xlm_roberta_relation_classifier",
            "available": False,
            "trained": False,
            "language": language,
            "limitation": "Statistical/XLM-R relation classifier is not trained in Sprint 3D; using rule-based pipeline.",
        }

    def classify(
        self,
        sentence_text: str,
        subject_entity: EntityRecordSchema,
        object_entity: EntityRecordSchema,
        entity_types: tuple[str, str],
        context: str | None = None,
    ) -> dict[str, Any] | None:
        return None
