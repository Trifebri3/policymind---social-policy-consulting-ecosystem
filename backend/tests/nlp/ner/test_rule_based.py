"""Tests for rule-based NER on Indonesian and English development texts."""

from app.nlp.ner import EntityExtractor


def test_rule_based_indonesian_multi_entity_extraction():
    text = (
        "Pemerintah Kabupaten Bandung bersama kelompok tani di Kecamatan Baleendah "
        "melaksanakan Program Rehabilitasi Lahan pada tahun anggaran 2026 dengan anggaran Rp 12,5 miliar "
        "untuk mendukung SDG 2 dan meningkatkan ketahanan pangan masyarakat."
    )
    extractor = EntityExtractor()
    res = extractor.extract(text, document_id="DOC-101", chunk_id="CH-01", language="id")

    by_type = {e.entity_type: [x.text for x in res.entities if x.entity_type == e.entity_type] for e in res.entities}
    assert "Pemerintah Kabupaten Bandung" in by_type.get("GOVERNMENT", [])
    assert "Kabupaten Bandung" in by_type.get("LOCATION", [])
    assert "Kecamatan Baleendah" in by_type.get("LOCATION", [])
    assert "kelompok tani" in by_type.get("ORGANIZATION", [])
    assert "SDG 2" in by_type.get("SDG", [])
    assert "ketahanan pangan" in by_type.get("ISSUE", [])
    assert "masyarakat" in by_type.get("POPULATION_GROUP", [])
    assert any("2026" in t for t in by_type.get("TIME_PERIOD", []))
    assert any("Rp 12,5 miliar" in t for t in by_type.get("RESOURCE", []))

    # Confidence must be None for rule-based extraction
    assert all(e.confidence is None for e in res.entities)
    assert all(e.extraction_method == "rule_based" for e in res.entities)
    assert all(e.source_type == "extracted" for e in res.entities)
    assert all(e.validation_status == "unvalidated" for e in res.entities)


def test_rule_based_english_and_no_arbitrary_capitalization():
    text = (
        "In 2024-2030, Ministry of Agriculture and World Bank address land degradation "
        "and food security for smallholder farmers under SDG 13. However, Every Capitalized Word Is Not An Org."
    )
    extractor = EntityExtractor()
    res = extractor.extract(text, document_id="DOC-102", chunk_id="CH-01", language="en")

    texts = {e.text for e in res.entities}
    assert "2024-2030" in texts
    assert "Ministry of Agriculture" in texts
    assert "World Bank" in texts
    assert "land degradation" in texts
    assert "food security" in texts
    assert "smallholder farmers" in texts
    assert "SDG 13" in texts
    assert "Every Capitalized Word Is Not An Org" not in texts
