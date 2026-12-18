"""Integration tests for Sprint 3C NER API endpoints."""

from fastapi.testclient import TestClient


def test_api_entities_extract_list_get_types_and_review(client: TestClient):
    # 1. GET /entities/types
    types_resp = client.get("/api/v1/entities/types")
    assert types_resp.status_code == 200
    assert len(types_resp.json()["entity_types"]) == 14

    # 2. POST /entities/extract
    ext1 = client.post(
        "/api/v1/entities/extract",
        json={
            "text": "Pemerintah Kabupaten Bandung melaksanakan rehabilitasi lahan untuk ketahanan pangan pada 2026.",
            "document_id": "DOC-API-1",
            "chunk_id": "CH-API-1",
            "language": "id",
        },
    )
    assert ext1.status_code == 200
    body1 = ext1.json()
    assert len(body1["entities"]) >= 4
    first_id = body1["entities"][0]["entity_id"]
    assert body1["entities"][0]["validation_status"] == "unvalidated"
    assert body1["entities"][0]["source_type"] == "extracted"

    # 3. Second extraction triggers cross-document resolution candidate
    ext2 = client.post(
        "/api/v1/entities/extract",
        json={
            "text": "Pemkab Bandung melaporkan capaian SDG 2.",
            "document_id": "DOC-API-2",
            "chunk_id": "CH-API-1",
            "language": "id",
        },
    )
    assert ext2.status_code == 200
    assert any(c["entity_type"] == "GOVERNMENT" for c in ext2.json()["resolution_candidates"])

    # 4. GET /entities with filter & pagination
    list_resp = client.get("/api/v1/entities?document_id=DOC-API-1&page=1&page_size=10")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] >= 4

    # 5. GET /entities/{id}
    get_resp = client.get(f"/api/v1/entities/{first_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["entity_id"] == first_id

    # 6. PATCH /entities/{id}/review
    rev_resp = client.patch(
        f"/api/v1/entities/{first_id}/review",
        json={"validation_status": "reviewed", "reviewer_note": "Verified span."},
    )
    assert rev_resp.status_code == 200
    assert rev_resp.json()["validation_status"] == "reviewed"
    assert rev_resp.json()["reviewer_note"] == "Verified span."

    # 7. Missing entity returns structured 404
    missing = client.get("/api/v1/entities/ENT-DOESNOTEXIST")
    assert missing.status_code == 404
    assert missing.json()["error_code"] == "ENTITY_NOT_FOUND"
