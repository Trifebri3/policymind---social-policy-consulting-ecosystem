"""Tests for exact character offsets, Unicode handling, overlapping spans, and provenance."""

import pytest

from app.nlp.ner import EntityExtractor


def test_exact_character_offsets_and_unicode():
    # Includes accented Unicode and multi-space formatting
    text = "Café\u0301  Pemkab Bandung   menargetkan SDG 2 pada 2026."
    extractor = EntityExtractor()

    # 1. Offsets relative to original_text
    res_orig = extractor.extract(text, document_id="DOC-OFF", chunk_id="CH-1", use_normalized_text=False)
    assert res_orig.offset_text_type == "original_text"
    for ent in res_orig.entities:
        assert text[ent.start_offset : ent.end_offset] == ent.text

    # 2. Offsets relative to normalized_text
    res_norm = extractor.extract(text, document_id="DOC-OFF", chunk_id="CH-1", use_normalized_text=True)
    assert res_norm.offset_text_type == "normalized_text"
    for ent in res_norm.entities:
        assert res_norm.source_text[ent.start_offset : ent.end_offset] == ent.text


def test_overlapping_spans_detected_and_missing_provenance_rejected():
    extractor = EntityExtractor()
    # "Pemerintah Kabupaten Bandung" (GOVERNMENT) overlaps "Kabupaten Bandung" (LOCATION)
    res = extractor.extract(
        "Pemerintah Kabupaten Bandung melaksanakan program irigasi.",
        document_id="DOC-OV",
        chunk_id="CH-1",
    )
    assert len(res.overlapping_spans) >= 1

    with pytest.raises(ValueError):
        extractor.extract("SDG 2", document_id="", chunk_id="CH-1")
