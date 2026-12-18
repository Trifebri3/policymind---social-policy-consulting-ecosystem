"""Tests for negation detection preventing false positive causal edges."""

from app.nlp.ner import EntityExtractor
from app.nlp.relations import (
    RuleBasedRelationExtractor,
    attribute_evidence,
    generate_candidate_pairs,
    get_default_relation_registry,
)


def test_negated_causal_statements_marked_negative_and_not_positive_causal():
    for text, lang in [
        ("Perubahan iklim tidak menyebabkan gagal panen.", "id"),
        ("Land degradation does not cause crop losses.", "en"),
    ]:
        ner = EntityExtractor().extract(text, document_id="DOC-NEG", chunk_id="CH-1", language=lang)
        reg = get_default_relation_registry()
        cands = generate_candidate_pairs(text, ner.entities, reg, chunk_id="CH-1")
        ext = RuleBasedRelationExtractor()
        rels = [
            attribute_evidence(raw, "DOC-NEG", "CH-1", lang)
            for c in cands
            for raw in ext.extract_for_candidate(text, c, language=lang)
        ]
        assert len(rels) >= 1
        r = rels[0]
        assert r.negation is True
        assert r.polarity == "negative"
        assert r.negation_trigger is not None
        assert r.causal_status != "reported_causal_claim"
