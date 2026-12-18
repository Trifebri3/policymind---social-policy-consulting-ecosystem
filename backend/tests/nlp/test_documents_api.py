"""Integration tests for Sprint 3A Document Intelligence API endpoints."""

from fastapi.testclient import TestClient

from tests.nlp.fixtures import (
    make_csv_bytes,
    make_docx_bytes,
    make_html_bytes,
    make_image_only_pdf_bytes,
    make_json_bytes,
    make_pdf_bytes,
    make_xlsx_bytes,
)


def test_api_upload_and_retrieve_pdf_and_duplicate_detection(client: TestClient):
    pdf_bytes = make_pdf_bytes([
        "Ketahanan pangan masyarakat di Kabupaten Bandung membutuhkan rehabilitasi lahan.",
        "Program irigasi petani kecil ditingkatkan pada tahun anggaran 2026.",
    ])

    resp1 = client.post(
        "/api/v1/documents/upload",
        files={"file": ("kebijakan_pangan.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp1.status_code == 200
    body1 = resp1.json()
    assert body1["is_duplicate"] is False
    doc = body1["document"]
    doc_id = doc["document_id"]
    assert doc["file_type"] == "pdf"
    assert doc["source_type"] == "uploaded_document"
    assert doc["validation_status"] == "unvalidated"
    assert doc["page_count"] == 2
    assert len(doc["chunks"]) >= 1

    # Duplicate upload returns existing record without re-processing
    resp2 = client.post(
        "/api/v1/documents/upload",
        files={"file": ("copy_kebijakan.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp2.status_code == 200
    body2 = resp2.json()
    assert body2["is_duplicate"] is True
    assert body2["document"]["document_id"] == doc_id

    # Retrieve list, detail, and chunks
    list_resp = client.get("/api/v1/documents?page=1&page_size=10")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    detail_resp = client.get(f"/api/v1/documents/{doc_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["document_id"] == doc_id

    chunks_resp = client.get(f"/api/v1/documents/{doc_id}/chunks?page=1&page_size=10")
    assert chunks_resp.status_code == 200
    chunks_body = chunks_resp.json()
    assert chunks_body["document_id"] == doc_id
    assert chunks_body["total"] >= 1
    assert chunks_body["items"][0]["source_provenance"]["document_id"] == doc_id


def test_api_upload_all_other_supported_formats(client: TestClient):
    uploads = [
        ("policy.docx", make_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        ("data.csv", make_csv_bytes(), "text/csv"),
        ("data.xlsx", make_xlsx_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        ("brief.html", make_html_bytes(), "text/html"),
        ("policy.json", make_json_bytes(), "application/json"),
        ("notes.txt", b"Sustainable rural development policy in 2026.", "text/plain"),
    ]
    for fname, raw, mime in uploads:
        resp = client.post("/api/v1/documents/upload", files={"file": (fname, raw, mime)})
        assert resp.status_code == 200, f"Failed for {fname}: {resp.text}"
        assert resp.json()["document"]["source_type"] == "uploaded_document"
        assert resp.json()["document"]["validation_status"] == "unvalidated"


def test_api_process_plain_text_and_pagination(client: TestClient):
    resp = client.post(
        "/api/v1/documents/process",
        json={
            "text": "The Ministry of Environment launched a watershed restoration program in 2026.",
            "title": "Watershed Note",
            "source_name": "manual_entry",
        },
    )
    assert resp.status_code == 200
    doc = resp.json()["document"]
    assert doc["file_type"] == "text"
    assert doc["language"] == "en"
    assert doc["source_type"] == "uploaded_document"
    assert doc["validation_status"] == "unvalidated"


def test_api_image_only_pdf_and_error_responses(client: TestClient):
    img_resp = client.post(
        "/api/v1/documents/upload",
        files={"file": ("scan.pdf", make_image_only_pdf_bytes(), "application/pdf")},
    )
    assert img_resp.status_code == 200
    img_doc = img_resp.json()["document"]
    assert img_doc["extraction_status"] == "requires_ocr"
    assert img_doc["ocr_required_pages"] == [1]

    empty_resp = client.post(
        "/api/v1/documents/upload",
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert empty_resp.status_code == 400
    assert empty_resp.json()["error_code"] == "EMPTY_DOCUMENT"

    bad_resp = client.post(
        "/api/v1/documents/upload",
        files={"file": ("bad.bin", b"\x00\x01\x02\xff", "application/octet-stream")},
    )
    assert bad_resp.status_code == 415
    assert bad_resp.json()["error_code"] == "UNSUPPORTED_FORMAT"

    not_found = client.get("/api/v1/documents/DOC-DOESNOTEXIST")
    assert not_found.status_code == 404
    assert not_found.json()["error_code"] == "DOCUMENT_NOT_FOUND"
