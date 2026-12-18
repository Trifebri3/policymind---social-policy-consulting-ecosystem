"""Tests for candidate claim detection."""

from app.services.claim_extraction.candidate_detector import detect_candidate_sentences


def test_candidate_detection_filters_questions_and_short_fragments():
    text = (
        "Ringkasan. "
        "Apakah program ini berhasil? "
        "Pada tahun 2025, sekitar 1.200 hektare lahan pertanian mengalami kekeringan."
    )
    cands = detect_candidate_sentences(text, document_id="DOC-1", chunk_id="CH-1")
    assert len(cands) == 1
    assert "1.200 hektare" in cands[0].text
    assert text[cands[0].start_offset : cands[0].end_offset] == cands[0].text
