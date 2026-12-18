"""Tests for Indonesian and English rule-based relation extraction and directionality."""

from app.nlp.ner import EntityExtractor
from app.nlp.relations import (
    RuleBasedRelationExtractor,
    attribute_evidence,
    generate_candidate_pairs,
    get_default_relation_registry,
)


def _run_extract(text: str, lang: str):
    ner = EntityExtractor().extract(text, document_id="DOC-R1", chunk_id="CH-1", language=lang)
    reg = get_default_relation_registry()
    cands = generate_candidate_pairs(text, ner.entities, reg, chunk_id="CH-1")
    ext = RuleBasedRelationExtractor()
    rels = []
    for c in cands:
        for raw in ext.extract_for_candidate(text, c, language=lang):
            rels.append(attribute_evidence(raw, "DOC-R1", "CH-1", lang))
    return rels


def test_indonesian_causal_association_and_governance_direction():
    text = (
        "Perubahan iklim menyebabkan penurunan produktivitas. "
        "Degradasi lahan berkaitan dengan kemiskinan pedesaan. "
        "Pemerintah Kabupaten Bandung melaksanakan Program Rehabilitasi Lahan."
    )
    rels = _run_extract(text, "id")
    triples = {(r.subject_text, r.predicate, r.object_text, r.causal_status) for r in rels}

    assert ("Perubahan iklim", "CAUSES", "penurunan produktivitas", "reported_causal_claim") in triples
    assert ("Degradasi lahan", "ASSOCIATED_WITH", "kemiskinan pedesaan", "association") in triples
    assert ("Program Rehabilitasi Lahan", "IMPLEMENTED_BY", "Pemerintah Kabupaten Bandung", "association") in triples


def test_english_causal_and_mitigation_patterns():
    text = (
        "Land degradation causes crop losses. "
        "Climate Adaptation Strategy mitigates food security."
    )
    rels = _run_extract(text, "en")
    triples = {(r.subject_text, r.predicate, r.object_text) for r in rels}
    assert ("Land degradation", "CAUSES", "crop losses") in triples
    assert ("Climate Adaptation Strategy", "MITIGATES", "food security") in triples
