"""Tests for evidence attribution offsets and provenance fields."""

from app.nlp.ner import EntityExtractor
from app.nlp.relations import (
    RuleBasedRelationExtractor,
    attribute_evidence,
    generate_candidate_pairs,
    get_default_relation_registry,
)


def test_evidence_offsets_and_governance_defaults():
    text = "Perubahan iklim menyebabkan penurunan produktivitas."
    ner = EntityExtractor().extract(text, document_id="DOC-EV", chunk_id="CH-1", language="id")
    reg = get_default_relation_registry()
    cands = generate_candidate_pairs(text, ner.entities, reg, chunk_id="CH-1")
    ext = RuleBasedRelationExtractor()
    rels = [
        attribute_evidence(raw, "DOC-EV", "CH-1", "id")
        for c in cands
        for raw in ext.extract_for_candidate(text, c, language="id")
    ]
    assert len(rels) == 1
    r = rels[0]
    assert text[r.evidence_start_offset : r.evidence_end_offset] == r.evidence_text
    assert text[r.subject_start_offset : r.subject_end_offset] == r.subject_text
    assert text[r.object_start_offset : r.object_end_offset] == r.object_text
    assert r.confidence is None
    assert r.validation_status == "unvalidated"
    assert r.source_type == "extracted"
