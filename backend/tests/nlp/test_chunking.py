"""Unit tests for semantic chunking, token budget, overlap, and provenance preservation."""

from app.nlp.ingestion import ingest_plain_text
from app.nlp.preprocessing import SemanticChunker, detect_language, normalize_segments
from app.schemas.nlp.document import ExtractedSegment


def _build_long_policy_text(num_sentences: int = 45) -> str:
    sentences = []
    for i in range(1, num_sentences + 1):
        sentences.append(
            f"Kalimat kebijakan nomor {i} menyatakan bahwa pemerintah daerah perlu memperkuat "
            f"irigasi pertanian, menjaga stabilitas harga pangan, serta melindungi petani kecil "
            f"di Kabupaten Bandung pada tahun 2026 dengan indikator produktivitas ke-{i}."
        )
    return " ".join(sentences)


def test_semantic_chunker_size_overlap_and_provenance():
    text = _build_long_policy_text(50)
    doc = ingest_plain_text(text, title="Policy Long Text")
    seg = ExtractedSegment(
        document_id=doc.document_id,
        segment_index=0,
        text=text,
        page=1,
        section="Kebijakan Pangan",
        extraction_method="plain-text",
        source_location="page:1",
        extraction_status="extracted",
    )
    norm_res, per_seg = normalize_segments([seg])
    lang_res = detect_language(norm_res.normalized_text)

    chunker = SemanticChunker(min_tokens=400, target_tokens=550, max_tokens=700, overlap_ratio=0.12)
    chunks = chunker.chunk(doc, [seg], per_seg, norm_res.normalized_text, lang_res)

    assert len(chunks) >= 2
    for idx, ch in enumerate(chunks):
        assert ch.chunk_id == f"{doc.document_id}-CH-{idx + 1:04d}"
        assert ch.document_id == doc.document_id
        assert ch.chunk_index == idx
        assert ch.token_count_approx <= 700
        assert ch.language == "id"
        assert ch.source_type == "uploaded_document"
        assert ch.validation_status == "unvalidated"
        assert ch.source_provenance.document_id == doc.document_id
        assert ch.source_provenance.sha256 == doc.sha256
        assert ch.page == 1
        assert ch.section == "Kebijakan Pangan"
        assert ch.start_offset is not None and ch.end_offset is not None
        assert ch.end_offset > ch.start_offset

    # Verify overlap: the start of chunk 1 should share trailing sentence(s) from chunk 0
    c0_sentences = [s.strip() for s in chunks[0].text.split(".") if s.strip()]
    c1_sentences = [s.strip() for s in chunks[1].text.split(".") if s.strip()]
    assert any(s in c1_sentences for s in c0_sentences[-4:])
