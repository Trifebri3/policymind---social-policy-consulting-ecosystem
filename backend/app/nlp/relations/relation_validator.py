"""Validation and deduplication for extracted relations."""

from app.nlp.relations.relation_registry import RelationRegistry
from app.schemas.nlp.entity import EntityRecordSchema
from app.schemas.nlp.relation import ExtractedRelationSchema


def validate_relation(
    relation: ExtractedRelationSchema,
    source_text: str,
    entities_by_id: dict[str, EntityRecordSchema],
    registry: RelationRegistry,
) -> bool:
    """Validate relation type, entity references, compatibility, offsets, and consistency."""
    if not registry.is_valid(relation.predicate):
        return False

    if relation.subject_entity_id == relation.object_entity_id:
        return False
    if relation.subject_entity_id not in entities_by_id or relation.object_entity_id not in entities_by_id:
        return False

    if not registry.is_compatible(relation.predicate, relation.subject_type, relation.object_type):
        return False

    # Verify evidence offsets match source_text
    if (
        relation.evidence_start_offset < 0
        or relation.evidence_end_offset <= relation.evidence_start_offset
        or relation.evidence_end_offset > len(source_text)
    ):
        return False
    if source_text[relation.evidence_start_offset : relation.evidence_end_offset] != relation.evidence_text:
        return False

    # Negation & modality consistency
    if relation.negation and relation.polarity != "negative":
        return False
    if relation.negation and relation.causal_status == "reported_causal_claim":
        return False

    return True


def deduplicate_relations(relations: list[ExtractedRelationSchema]) -> list[ExtractedRelationSchema]:
    """Remove duplicate (subject_entity_id, predicate, object_entity_id, sentence_id) relations."""
    seen: set[tuple[str, str, str, str]] = set()
    unique: list[ExtractedRelationSchema] = []
    for rel in relations:
        key = (rel.subject_entity_id, rel.predicate, rel.object_entity_id, rel.sentence_id)
        if key not in seen:
            seen.add(key)
            unique.append(rel)
    return unique
