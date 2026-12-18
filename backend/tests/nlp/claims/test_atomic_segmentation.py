"""Tests for atomic claim segmentation preserving meaning and offsets."""

from app.services.claim_extraction.atomic_segmenter import segment_atomic_claims
from app.services.claim_extraction.candidate_detector import detect_candidate_sentences


def test_atomic_segmentation_splits_compound_clauses_and_preserves_lists():
    compound = (
        "Deforestasi di wilayah hulu meningkatkan risiko banjir di hilir; "
        "sedangkan alih fungsi lahan menurunkan produktivitas petani kecil."
    )
    cand = detect_candidate_sentences(compound, "DOC-2", "CH-1")[0]
    segs = segment_atomic_claims(cand, split_compound=True)
    assert len(segs) == 2
    for seg in segs:
        assert compound[seg.start_offset : seg.end_offset] == seg.claim_text

    # Simple list should not be broken
    simple = "Program ini melindungi petani, nelayan, dan buruh di Kabupaten Bandung."
    cand2 = detect_candidate_sentences(simple, "DOC-2", "CH-2")[0]
    segs2 = segment_atomic_claims(cand2, split_compound=True)
    assert len(segs2) == 1
