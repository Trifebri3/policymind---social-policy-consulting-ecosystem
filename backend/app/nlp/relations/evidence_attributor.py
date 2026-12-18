"""Evidence attribution building provenance-preserving relation records."""

from datetime import UTC, datetime
import uuid

from app.nlp.relations.relation_normalizer import normalize_predicate
from app.nlp.relations.relation_patterns import RELATION_PATTERN_VERSION
from app.nlp.relations.rule_based_extractor import RawRelationMatch
from app.schemas.nlp.relation import ExtractedRelationSchema


def attribute_evidence(
    raw: RawRelationMatch,
    document_id: str,
    chunk_id: str,
    language: str,
) -> ExtractedRelationSchema:
    """Attach exact sentence, entity, and offset provenance to a raw relation match."""
    cand = raw.candidate
    subj = cand.subject
    obj = cand.object

    return ExtractedRelationSchema(
        relation_id=f"REL-{uuid.uuid4().hex[:12].upper()}",
        subject_entity_id=subj.entity_id,
        object_entity_id=obj.entity_id,
        subject_text=subj.text,
        object_text=obj.text,
        subject_type=subj.entity_type,
        object_type=obj.entity_type,
        predicate=raw.predicate,
        normalized_predicate=normalize_predicate(raw.predicate),
        document_id=document_id,
        chunk_id=chunk_id,
        sentence_id=cand.sentence_id,
        evidence_text=cand.sentence_text,
        evidence_start_offset=cand.sentence_start,
        evidence_end_offset=cand.sentence_end,
        subject_start_offset=subj.start_offset,
        subject_end_offset=subj.end_offset,
        object_start_offset=obj.start_offset,
        object_end_offset=obj.end_offset,
        relation_trigger=raw.relation_trigger,
        modality=raw.modality.modality,
        modality_trigger=raw.modality.trigger,
        negation=raw.negation.negation,
        polarity=raw.negation.polarity,
        negation_trigger=raw.negation.trigger,
        causal_status=raw.causal_status,
        language=language,
        extraction_method="rule_based",
        algorithm_version=f"rule_based-{RELATION_PATTERN_VERSION}",
        confidence=None,
        validation_status="unvalidated",
        source_type="extracted",
        created_at=datetime.now(UTC),
    )
