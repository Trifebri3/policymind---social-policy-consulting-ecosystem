"""Relation Extraction Engine package (Sprint 3D)."""

from app.nlp.relations.candidate_generator import (
    RelationCandidatePair,
    SentenceSpan,
    generate_candidate_pairs,
    segment_sentences_with_offsets,
)
from app.nlp.relations.evidence_attributor import attribute_evidence
from app.nlp.relations.evaluation import (
    GoldRelationLink,
    GoldRelationSample,
    evaluate_relations_on_gold,
)
from app.nlp.relations.modality_detector import ModalityResult, detect_modality
from app.nlp.relations.negation_detector import NegationResult, detect_negation
from app.nlp.relations.relation_classifier import (
    StatisticalRelationClassifierInterface,
    XLMRRelationClassifierStub,
)
from app.nlp.relations.relation_normalizer import normalize_predicate
from app.nlp.relations.relation_patterns import RELATION_PATTERN_VERSION
from app.nlp.relations.relation_registry import (
    RelationRegistry,
    UnknownRelationTypeError,
    get_default_relation_registry,
)
from app.nlp.relations.relation_service import RelationService, RelationServiceError
from app.nlp.relations.relation_validator import deduplicate_relations, validate_relation
from app.nlp.relations.rule_based_extractor import RawRelationMatch, RuleBasedRelationExtractor

__all__ = [
    "GoldRelationLink",
    "GoldRelationSample",
    "ModalityResult",
    "NegationResult",
    "RELATION_PATTERN_VERSION",
    "RawRelationMatch",
    "RelationCandidatePair",
    "RelationRegistry",
    "RelationService",
    "RelationServiceError",
    "RuleBasedRelationExtractor",
    "SentenceSpan",
    "StatisticalRelationClassifierInterface",
    "UnknownRelationTypeError",
    "XLMRRelationClassifierStub",
    "attribute_evidence",
    "deduplicate_relations",
    "detect_modality",
    "detect_negation",
    "evaluate_relations_on_gold",
    "generate_candidate_pairs",
    "get_default_relation_registry",
    "normalize_predicate",
    "segment_sentences_with_offsets",
    "validate_relation",
]
