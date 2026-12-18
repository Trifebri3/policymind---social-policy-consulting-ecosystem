"""Named Entity Recognition (NER) engine package (Sprint 3C)."""

from app.nlp.ner.entity_dictionary import ENTITY_DICTIONARY_VERSION
from app.nlp.ner.entity_extractor import EntityExtractor
from app.nlp.ner.entity_normalizer import normalize_entity_surface
from app.nlp.ner.entity_registry import (
    EntityRegistry,
    UnknownEntityTypeError,
    get_default_entity_registry,
)
from app.nlp.ner.entity_resolver import find_resolution_candidates
from app.nlp.ner.entity_service import EntityService, EntityServiceError
from app.nlp.ner.evaluation import (
    GoldDocumentSample,
    GoldEntitySpan,
    evaluate_ner_on_gold,
    evaluate_resolution_precision,
)
from app.nlp.ner.rule_based_ner import RuleBasedNER
from app.nlp.ner.span_validator import (
    deduplicate_entities,
    detect_overlapping_spans,
    validate_entity_span,
)
from app.nlp.ner.statistical_ner import (
    SpacyStatisticalNER,
    StatisticalNERInterface,
    XLMRTokenClassifierStub,
)

__all__ = [
    "ENTITY_DICTIONARY_VERSION",
    "EntityExtractor",
    "EntityRegistry",
    "EntityService",
    "EntityServiceError",
    "GoldDocumentSample",
    "GoldEntitySpan",
    "RuleBasedNER",
    "SpacyStatisticalNER",
    "StatisticalNERInterface",
    "UnknownEntityTypeError",
    "XLMRTokenClassifierStub",
    "deduplicate_entities",
    "detect_overlapping_spans",
    "evaluate_ner_on_gold",
    "evaluate_resolution_precision",
    "find_resolution_candidates",
    "get_default_entity_registry",
    "normalize_entity_surface",
    "validate_entity_span",
]
