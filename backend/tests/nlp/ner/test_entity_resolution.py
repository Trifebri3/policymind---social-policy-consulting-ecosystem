"""Tests for cross-document entity resolution candidate matching."""

from app.nlp.ner import EntityExtractor, find_resolution_candidates


def test_entity_resolution_alias_and_fuzzy_require_human_approval():
    extractor = EntityExtractor()
    res1 = extractor.extract(
        "Pemerintah Kabupaten Bandung meluncurkan program irigasi.",
        document_id="DOC-A",
        chunk_id="CH-1",
        language="id",
    )
    res2 = extractor.extract(
        "Pemkab Bandung memperluas rehabilitasi lahan.",
        document_id="DOC-B",
        chunk_id="CH-1",
        language="id",
    )

    candidates = find_resolution_candidates(res2.entities, res1.entities)
    gov_match = next(c for c in candidates if c.entity_type == "GOVERNMENT")
    assert gov_match.match_type == "alias"
    assert gov_match.canonical_name == "Pemerintah Kabupaten Bandung"
    assert gov_match.requires_human_approval is True
