"""Unit tests for language detection and text normalization."""

from app.nlp.preprocessing import detect_language, normalize_segments, normalize_text
from app.schemas.nlp.document import ExtractedSegment


def test_language_detection_indonesian_and_english():
    id_text = (
        "Pemerintah daerah mendorong program ketahanan pangan berkelanjutan untuk meningkatkan "
        "kesejahteraan petani kecil di pedesaan."
    )
    en_text = (
        "The regional government is implementing a sustainable food security program to improve "
        "the economic resilience of smallholder farmers."
    )

    res_id = detect_language(id_text)
    assert res_id.language == "id"
    assert res_id.confidence is not None and res_id.confidence >= 0.6
    assert res_id.is_reliable is True

    res_en = detect_language(en_text)
    assert res_en.language == "en"
    assert res_en.confidence is not None and res_en.confidence >= 0.6
    assert res_en.is_reliable is True


def test_language_detection_short_or_ambiguous_safe_fallback():
    assert detect_language("").language == "unknown"
    assert detect_language("12345 67890").language == "unknown"
    short_res = detect_language("ok")
    assert short_res.language == "unknown"
    assert short_res.is_reliable is False


def test_unicode_and_artifact_normalization_preserves_meaningful_entities():
    # Decomposed Unicode + zero-width space + soft hyphen + hyphenated linebreak + extra spaces
    raw = (
        "Pemerintah\u200b Kabupaten   Bandung mengalokasikan Rp 12,5 miliar pada 18 Agustus 2026.\n"
        "Rehabili-\ntasi lahan\u00ad di Jawa Barat mencakup 500 hektar untuk SDG 2 (e\u0301)."
    )
    norm = normalize_text(raw)

    assert "\u200b" not in norm
    assert "\u00ad" not in norm
    assert "Rehabilitasi lahan" in norm
    assert "Kabupaten Bandung" in norm
    assert "Rp 12,5 miliar" in norm
    assert "18 Agustus 2026" in norm
    assert "500 hektar" in norm
    assert "SDG 2" in norm
    assert "\u00e9" in norm  # NFC composed é


def test_repeated_header_footer_removal_across_pages():
    segments = [
        ExtractedSegment(
            document_id="DOC-TEST1",
            segment_index=i,
            text=f"Kementerian PPN/Bappenas - Draft Internal\n\nIsi halaman {i + 1} tentang ketahanan pangan.\n\nHalaman Rahasia",
            page=i + 1,
            extraction_method="pymupdf",
            source_location=f"page:{i + 1}",
            extraction_status="extracted",
        )
        for i in range(4)
    ]

    norm_res, per_seg = normalize_segments(segments)
    assert "Kementerian PPN/Bappenas - Draft Internal" in norm_res.removed_headers_footers
    assert "Halaman Rahasia" in norm_res.removed_headers_footers
    assert "Kementerian PPN/Bappenas - Draft Internal" not in norm_res.normalized_text
    assert "Kementerian PPN/Bappenas - Draft Internal" in norm_res.original_text
    assert len(per_seg) == 4
