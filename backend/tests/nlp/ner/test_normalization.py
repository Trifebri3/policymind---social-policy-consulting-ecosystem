"""Tests for entity surface normalization preserving original text."""

from app.nlp.ner import EntityExtractor, normalize_entity_surface


def test_alias_and_structured_normalization_preserves_surface():
    assert normalize_entity_surface("Pemkab Bandung", "GOVERNMENT") == "Pemerintah Kabupaten Bandung"
    assert normalize_entity_surface("Pemda Kabupaten Bandung", "GOVERNMENT") == "Pemerintah Kabupaten Bandung"
    assert normalize_entity_surface("tpb 2", "SDG") == "SDG 2"
    assert normalize_entity_surface("2024 – 2030", "TIME_PERIOD") == "2024-2030"

    extractor = EntityExtractor()
    res = extractor.extract(
        "Pemkab Bandung mendukung TPB 2 untuk ketahanan pangan.",
        document_id="DOC-NORM",
        chunk_id="CH-1",
        language="id",
    )
    gov = next(e for e in res.entities if e.entity_type == "GOVERNMENT")
    assert gov.text == "Pemkab Bandung"
    assert gov.normalized_name == "Pemerintah Kabupaten Bandung"
