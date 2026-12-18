"""Tests for modality detection downgrading tentative causal claims."""

from app.nlp.ner import EntityExtractor
from app.nlp.relations import (
    RuleBasedRelationExtractor,
    attribute_evidence,
    generate_candidate_pairs,
    get_default_relation_registry,
)


def test_tentative_modality_downgrades_causes_to_may_contribute_to():
    for text, lang, expected_trigger in [
        ("Perubahan iklim dapat menyebabkan penurunan produktivitas.", "id", "dapat"),
        ("Land degradation may cause crop losses.", "en", "may"),
    ]:
        ner = EntityExtractor().extract(text, document_id="DOC-MOD", chunk_id="CH-1", language=lang)
        reg = get_default_relation_registry()
        cands = generate_candidate_pairs(text, ner.entities, reg, chunk_id="CH-1")
        ext = RuleBasedRelationExtractor()
        rels = [
            attribute_evidence(raw, "DOC-MOD", "CH-1", lang)
            for c in cands
            for raw in ext.extract_for_candidate(text, c, language=lang)
        ]
        assert len(rels) >= 1
        r = rels[0]
        assert r.predicate == "MAY_CONTRIBUTE_TO"
        assert r.modality == "possible"
        assert r.modality_trigger == expected_trigger
        assert r.causal_status == "reported_causal_claim"
