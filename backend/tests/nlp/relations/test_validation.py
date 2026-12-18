"""Tests for relation validation, entity reference integrity, and deduplication."""

from app.nlp.ner import EntityExtractor
from app.nlp.relations import (
    RuleBasedRelationExtractor,
    attribute_evidence,
    deduplicate_relations,
    generate_candidate_pairs,
    get_default_relation_registry,
    validate_relation,
)


def test_relation_validator_rejects_bad_refs_offsets_and_duplicates():
    text = "Perubahan iklim menyebabkan penurunan produktivitas."
    ner = EntityExtractor().extract(text, document_id="DOC-V1", chunk_id="CH-1", language="id")
    reg = get_default_relation_registry()
    entities_by_id = {e.entity_id: e for e in ner.entities}
    cands = generate_candidate_pairs(text, ner.entities, reg, chunk_id="CH-1")
    raw = RuleBasedRelationExtractor().extract_for_candidate(text, cands[0], language="id")[0]
    rel = attribute_evidence(raw, "DOC-V1", "CH-1", "id")

    assert validate_relation(rel, text, entities_by_id, reg) is True

    # Tampered entity reference
    bad_ref = rel.model_copy(update={"subject_entity_id": "ENT-MISSING"})
    assert validate_relation(bad_ref, text, entities_by_id, reg) is False

    # Tampered evidence offset
    bad_off = rel.model_copy(update={"evidence_end_offset": rel.evidence_end_offset - 2})
    assert validate_relation(bad_off, text, entities_by_id, reg) is False

    # Deduplication
    assert len(deduplicate_relations([rel, rel])) == 1
