"""Span validation, exact offset verification, deduplication, and overlap detection."""

from typing import Any

from app.schemas.nlp.entity import EntityRecordSchema


def validate_entity_span(entity: EntityRecordSchema, source_text: str) -> bool:
    """Verify that character offsets are in-bounds and match entity.text exactly."""
    if entity.start_offset < 0 or entity.end_offset <= entity.start_offset:
        return False
    if entity.end_offset > len(source_text):
        return False
    return source_text[entity.start_offset : entity.end_offset] == entity.text


def deduplicate_entities(entities: list[EntityRecordSchema]) -> list[EntityRecordSchema]:
    """Remove exact duplicate (start_offset, end_offset, entity_type) entities within a chunk."""
    seen: set[tuple[int, int, str]] = set()
    unique: list[EntityRecordSchema] = []
    for ent in sorted(entities, key=lambda e: (e.start_offset, -(e.end_offset - e.start_offset), e.entity_type)):
        key = (ent.start_offset, ent.end_offset, ent.entity_type)
        if key not in seen:
            seen.add(key)
            unique.append(ent)
    return unique


def detect_overlapping_spans(entities: list[EntityRecordSchema]) -> list[dict[str, Any]]:
    """Detect overlapping or nested entity spans for transparency and downstream review."""
    overlaps: list[dict[str, Any]] = []
    ordered = sorted(entities, key=lambda e: (e.start_offset, e.end_offset))
    for i in range(len(ordered)):
        a = ordered[i]
        for j in range(i + 1, len(ordered)):
            b = ordered[j]
            if b.start_offset >= a.end_offset:
                break
            overlaps.append(
                {
                    "first_entity_id": a.entity_id,
                    "first_text": a.text,
                    "first_type": a.entity_type,
                    "second_entity_id": b.entity_id,
                    "second_text": b.text,
                    "second_type": b.entity_type,
                    "overlap_range": [max(a.start_offset, b.start_offset), min(a.end_offset, b.end_offset)],
                }
            )
    return overlaps
