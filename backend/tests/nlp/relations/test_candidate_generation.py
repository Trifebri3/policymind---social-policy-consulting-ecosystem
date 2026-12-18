"""Tests for candidate entity pair generation and combinatorial control."""

from app.nlp.ner import EntityExtractor
from app.nlp.relations import generate_candidate_pairs, get_default_relation_registry


def test_candidate_generation_respects_sentence_bounds_and_max_limit():
    text = (
        "Perubahan iklim menyebabkan penurunan produktivitas. "
        "Pemerintah Kabupaten Bandung melaksanakan program rehabilitasi lahan di Kecamatan Baleendah."
    )
    ner = EntityExtractor().extract(text, document_id="DOC-C1", chunk_id="CH-1", language="id")
    reg = get_default_relation_registry()

    pairs = generate_candidate_pairs(text, ner.entities, reg, chunk_id="CH-1", max_candidates=20)
    assert len(pairs) >= 1
    # Every candidate pair must belong to the same sentence when context_window_sentences=0
    for p in pairs:
        assert p.subject.start_offset >= p.sentence_start and p.subject.end_offset <= p.sentence_end
        assert p.object.start_offset >= p.sentence_start and p.object.end_offset <= p.sentence_end

    capped = generate_candidate_pairs(text, ner.entities, reg, chunk_id="CH-1", max_candidates=2)
    assert len(capped) <= 2
