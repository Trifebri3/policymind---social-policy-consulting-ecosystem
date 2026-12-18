"""Modular NER extractor combining rule-based and optional statistical NER."""

from datetime import UTC, datetime
import uuid

from app.nlp.ner.entity_dictionary import ENTITY_DICTIONARY_VERSION
from app.nlp.ner.entity_normalizer import normalize_entity_surface
from app.nlp.ner.entity_registry import EntityRegistry, get_default_entity_registry
from app.nlp.ner.rule_based_ner import RuleBasedNER
from app.nlp.ner.span_validator import (
    deduplicate_entities,
    detect_overlapping_spans,
    validate_entity_span,
)
from app.nlp.ner.statistical_ner import SpacyStatisticalNER, StatisticalNERInterface
from app.nlp.preprocessing.language_detector import detect_language
from app.nlp.preprocessing.normalizer import normalize_text
from app.schemas.nlp.entity import EntityRecordSchema, OffsetTextType
from app.schemas.nlp.ner_result import NerExtractionResult


class EntityExtractor:
    """Extracts provenance-preserving entities from Indonesian and English texts."""

    def __init__(
        self,
        registry: EntityRegistry | None = None,
        statistical_ner: StatisticalNERInterface | None = None,
    ) -> None:
        self._registry = registry or get_default_entity_registry()
        self._rule_ner = RuleBasedNER(self._registry)
        self._stat_ner = statistical_ner or SpacyStatisticalNER()

    def extract(
        self,
        text: str,
        document_id: str = "DOC-ADHOC",
        chunk_id: str = "CH-ADHOC",
        language: str | None = None,
        use_normalized_text: bool = False,
    ) -> NerExtractionResult:
        """Extract validated entities with exact character offsets and governance defaults."""
        if not text or not text.strip():
            raise ValueError("Input text cannot be empty or whitespace-only.")
        if not document_id.strip() or not chunk_id.strip():
            raise ValueError("document_id and chunk_id are required for entity provenance.")

        offset_text_type: OffsetTextType = "normalized_text" if use_normalized_text else "original_text"
        source_text = normalize_text(text) if use_normalized_text else text

        resolved_lang = (language or detect_language(source_text).language).strip().lower()
        stat_status = self._stat_ner.status(resolved_lang)
        warnings: list[str] = []
        if not stat_status.get("available") and stat_status.get("limitation"):
            warnings.append(str(stat_status["limitation"]))

        raw_matches = self._rule_ner.extract(source_text, language=resolved_lang)
        if stat_status.get("available"):
            raw_matches.extend(self._stat_ner.extract(source_text, language=resolved_lang))

        now = datetime.now(UTC)
        entities: list[EntityRecordSchema] = []
        for match in raw_matches:
            if not self._registry.is_valid(match.entity_type):
                continue
            normalized_name = normalize_entity_surface(match.text, entity_type=match.entity_type)
            candidate = EntityRecordSchema(
                entity_id=f"ENT-{uuid.uuid4().hex[:12].upper()}",
                document_id=document_id,
                chunk_id=chunk_id,
                text=match.text,
                normalized_name=normalized_name,
                entity_type=match.entity_type,
                start_offset=match.start_offset,
                end_offset=match.end_offset,
                offset_text_type=offset_text_type,
                language=resolved_lang,
                extraction_method=match.extraction_method,
                confidence=match.confidence,
                validation_status="unvalidated",
                source_type="extracted",
                dictionary_version=match.dictionary_version,
                rule_id=match.rule_id,
                created_at=now,
            )
            if validate_entity_span(candidate, source_text):
                entities.append(candidate)

        deduped = deduplicate_entities(entities)
        overlaps = detect_overlapping_spans(deduped)

        return NerExtractionResult(
            document_id=document_id,
            chunk_id=chunk_id,
            language=resolved_lang,
            offset_text_type=offset_text_type,
            source_text=source_text,
            entities=deduped,
            overlapping_spans=overlaps,
            resolution_candidates=[],
            statistical_model_status=stat_status,
            dictionary_version=ENTITY_DICTIONARY_VERSION,
            warnings=warnings,
        )
