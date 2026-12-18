"""Modular statistical NER interface (spaCy baseline check + future XLM-R stub)."""

from abc import ABC, abstractmethod
import importlib.util
from typing import Any

from app.nlp.ner.rule_based_ner import RawEntityMatch


class StatisticalNERInterface(ABC):
    """Abstract interface for statistical/neural NER backends."""

    @abstractmethod
    def status(self, language: str) -> dict[str, Any]:
        """Report model availability and limitations for a target language."""

    @abstractmethod
    def extract(self, text: str, language: str) -> list[RawEntityMatch]:
        """Extract statistical entities if a suitable model is available."""


class SpacyStatisticalNER(StatisticalNERInterface):
    """Optional spaCy NER wrapper that never substitutes English-only models for Indonesian."""

    _SPACY_TO_POLICYMIND = {
        "ORG": "ORGANIZATION",
        "GPE": "LOCATION",
        "LOC": "LOCATION",
        "DATE": "TIME_PERIOD",
    }

    def __init__(self) -> None:
        self._spacy_installed = importlib.util.find_spec("spacy") is not None
        self._loaded_models: dict[str, Any] = {}

    def _select_model_name(self, language: str) -> str | None:
        if language == "id":
            candidates = ("id_core_news_sm", "xx_ent_wiki_sm")
        elif language == "en":
            candidates = ("en_core_web_sm", "xx_ent_wiki_sm")
        else:
            candidates = ("xx_ent_wiki_sm",)

        for name in candidates:
            if importlib.util.find_spec(name) is not None:
                return name
        return None

    def status(self, language: str) -> dict[str, Any]:
        if not self._spacy_installed:
            return {
                "backend": "spacy",
                "available": False,
                "language": language,
                "model": None,
                "limitation": "spaCy is not installed; retaining rule-based NER pipeline.",
            }
        model_name = self._select_model_name(language)
        if model_name is None:
            return {
                "backend": "spacy",
                "available": False,
                "language": language,
                "model": None,
                "limitation": (
                    f"No suitable spaCy model installed for language '{language}' "
                    "(refusing to substitute an English-only model for Indonesian); retaining rule-based NER."
                ),
            }
        return {
            "backend": "spacy",
            "available": True,
            "language": language,
            "model": model_name,
            "limitation": None,
        }

    def extract(self, text: str, language: str) -> list[RawEntityMatch]:
        info = self.status(language)
        if not info["available"]:
            return []

        import spacy

        model_name = info["model"]
        if model_name not in self._loaded_models:
            self._loaded_models[model_name] = spacy.load(model_name)

        nlp = self._loaded_models[model_name]
        doc = nlp(text)
        results: list[RawEntityMatch] = []
        for ent in doc.ents:
            mapped_type = self._SPACY_TO_POLICYMIND.get(ent.label_)
            if not mapped_type:
                continue
            results.append(
                RawEntityMatch(
                    text=ent.text,
                    entity_type=mapped_type,
                    start_offset=ent.start_char,
                    end_offset=ent.end_char,
                    extraction_method=f"statistical_spacy:{model_name}",
                    confidence=None,
                    dictionary_version=None,
                    rule_id=None,
                )
            )
        return results


class XLMRTokenClassifierStub(StatisticalNERInterface):
    """Interface placeholder for future fine-tuned XLM-R token-classification experiments."""

    def status(self, language: str) -> dict[str, Any]:
        return {
            "backend": "xlm_roberta_token_classification",
            "available": False,
            "trained": False,
            "language": language,
            "limitation": "XLM-R token-classification model is not trained in Sprint 3C.",
        }

    def extract(self, text: str, language: str) -> list[RawEntityMatch]:
        return []
