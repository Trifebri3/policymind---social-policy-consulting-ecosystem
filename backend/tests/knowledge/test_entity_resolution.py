"""Tests for Entity Resolution normalization, matching, ambiguous review, and merge audit."""

from fastapi.testclient import TestClient

from app.services.entity_resolution.normalizer import normalize_for_resolution


def test_entity_resolution_normalization():
    k1, c1 = normalize_for_resolution("Pemkab Bandung", "GOVERNMENT")
    k2, c2 = normalize_for_resolution("Pemerintah Kab. Bandung", "GOVERNMENT")
    assert k1 == k2
    assert c1 == "Pemerintah Kabupaten Bandung"
    assert c2 == "Pemerintah Kabupaten Bandung"


def test_api_entity_resolution_and_human_approved_merge(kb_client: TestClient):
    # Extract two entities with different surface forms in two documents
    kb_client.post(
        "/api/v1/entities/extract",
        json={"text": "Pemerintah Kabupaten Bandung meluncurkan program irigasi.", "document_id": "DOC-ER-1", "chunk_id": "CH-1", "language": "id"},
    )
    kb_client.post(
        "/api/v1/entities/extract",
        json={"text": "Pemkab Bandung memperluas rehabilitasi lahan.", "document_id": "DOC-ER-2", "chunk_id": "CH-1", "language": "id"},
    )

    res_resp = kb_client.post("/api/v1/entities/resolve", json={"fuzzy_threshold": 0.78})
    assert res_resp.status_code == 200
    body = res_resp.json()
    assert body["candidates_found"] >= 1
    gov_cand = next(c for c in body["candidates"] if c["entity_type"] == "GOVERNMENT")
    assert gov_cand["resolution_status"] == "pending_review"
    assert gov_cand["requires_human_approval"] is True

    # Human reviewer approves merge
    rev_resp = kb_client.patch(
        f"/api/v1/entities/resolution-candidates/{gov_cand['resolution_id']}/review",
        json={
            "resolution_status": "merged",
            "reviewer_id": "curator-01",
            "canonical_name": "Pemerintah Kabupaten Bandung",
            "reviewer_note": "Confirmed same regional government.",
        },
    )
    assert rev_resp.status_code == 200
    assert rev_resp.json()["resolution_status"] == "merged"

    # Both original entities are preserved in DB (never deleted) with updated canonical normalized_name
    e1 = kb_client.get(f"/api/v1/entities/{gov_cand['source_entity_id']}").json()
    e2 = kb_client.get(f"/api/v1/entities/{gov_cand['target_entity_id']}").json()
    assert e1["normalized_name"] == "Pemerintah Kabupaten Bandung"
    assert e2["normalized_name"] == "Pemerintah Kabupaten Bandung"
