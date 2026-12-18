"""Unit tests for document ingestion, validation, deduplication, and temp-file safety."""

import pytest

from app.nlp.ingestion import (
    DocumentIngestionError,
    extract_document_metadata,
    ingest_bytes,
    ingest_plain_text,
    temporary_document_file,
)
from tests.nlp.fixtures import (
    make_csv_bytes,
    make_docx_bytes,
    make_html_bytes,
    make_json_bytes,
    make_pdf_bytes,
    make_xlsx_bytes,
)


def test_ingest_supported_formats_and_magic_byte_detection():
    samples = [
        ("report.pdf", "application/pdf", make_pdf_bytes(["Policy report page 1"]), "pdf"),
        ("brief.docx", None, make_docx_bytes(), "docx"),
        ("data.xlsx", None, make_xlsx_bytes(), "xlsx"),
        ("data.csv", "text/csv", make_csv_bytes(), "csv"),
        ("page.html", "text/html", make_html_bytes(), "html"),
        ("record.json", "application/json", make_json_bytes(), "json"),
        ("notes.txt", "text/plain", b"Ketahanan pangan nasional 2026.", "txt"),
    ]

    for fname, mime, raw, expected_type in samples:
        ingested = ingest_bytes(raw, filename=fname, declared_mime_type=mime)
        assert ingested.file_type == expected_type
        assert ingested.document_id.startswith("DOC-")
        assert len(ingested.sha256) == 64
        assert ingested.source_type == "uploaded_document"
        assert ingested.validation_status == "unvalidated"


def test_ingest_sanitizes_traversal_filename():
    ingested = ingest_bytes(b"Safe policy text content.", filename="../../secrets/report.txt")
    assert ingested.original_filename == "report.txt"


def test_ingest_rejects_empty_file_and_empty_text():
    with pytest.raises(DocumentIngestionError) as exc_info:
        ingest_bytes(b"", filename="empty.txt")
    assert exc_info.value.error_code == "EMPTY_DOCUMENT"

    with pytest.raises(DocumentIngestionError) as exc_text:
        ingest_plain_text("   \n\t  ")
    assert exc_text.value.error_code == "EMPTY_DOCUMENT"


def test_ingest_rejects_oversized_file():
    with pytest.raises(DocumentIngestionError) as exc_info:
        ingest_bytes(b"A" * 2048, filename="big.txt", max_size_bytes=1024)
    assert exc_info.value.error_code == "FILE_TOO_LARGE"
    assert exc_info.value.status_code == 413


def test_ingest_rejects_unsupported_binary_and_mime_mismatch():
    with pytest.raises(DocumentIngestionError) as exc_bin:
        ingest_bytes(b"\x00\x01\x02\x03\xff\xfe", filename="binary.bin")
    assert exc_bin.value.error_code == "UNSUPPORTED_FORMAT"

    with pytest.raises(DocumentIngestionError) as exc_mime:
        ingest_bytes(
            make_pdf_bytes(["Hello"]),
            filename="doc.pdf",
            declared_mime_type="application/x-msdownload",
        )
    assert exc_mime.value.error_code == "UNSUPPORTED_MEDIA_TYPE"


def test_temporary_document_file_cleans_up():
    with temporary_document_file(b"sample bytes", suffix=".txt") as path:
        assert path.exists()
        assert path.read_bytes() == b"sample bytes"
    assert not path.exists()


def test_metadata_extraction_excludes_local_paths():
    ingested = ingest_bytes(make_docx_bytes(), filename="policy.docx")
    meta = extract_document_metadata(ingested)
    assert meta["file_type"] == "docx"
    assert meta["title"] == "Rencana Aksi Pangan Daerah 2026"
    assert "path" not in meta
