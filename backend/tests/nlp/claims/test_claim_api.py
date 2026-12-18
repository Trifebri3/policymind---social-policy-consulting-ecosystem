"""Integration tests for Sprint 3E Claims and Evidence Links API endpoints."""

from fastapi.testclient import TestClient


def test_api_claim_extraction_idempotency_and_review_workflow(client: TestClient):
    # 1. Ingest a document via Sprint 3A API
    doc_resp = client.post(
        "/api/v1/documents/process",
        json={
            "text": (
                "Pada tahun 2025, sekitar 1.200 hektare lahan pertanian mengalami kekeringan di Kabupaten Bandung. "
                "Kondisi tersebut diduga berkaitan dengan perubahan pola curah hujan."
            ),
            "title": "Laporan Kekeringan 2025",
        },
    )
    assert doc_resp.status_code == 200
    doc_id = doc_resp.json()["document"]["document_id"]

    # 2. Extract claims & link evidence
    ext1 = client.post(
        "/api/v1/claims/extract",
        json={
            "document_id": doc_id,
            "options": {"extract_atomic_claims": True, "extract_attributes": True, "link_evidence": True},
        },
    )
    assert ext1.status_code == 200
    body1 = ext1.json()
    assert body1["claims_extracted"] >= 2
    assert body1["evidence_links_created"] >= 2
    assert body1["validation_status"] == "unvalidated"
    assert body1["verification_status"] == "unverified"

    first_claim = body1["claims"][0]
    claim_id = first_claim["claim_id"]
    assert first_claim["extraction_status"] == "extracted"
    assert first_claim["review_status"] == "pending_review"
    assert first_claim["verification_status"] == "unverified"

    # 3. Idempotency: re-running extraction on same document creates 0 duplicate links/claims
    ext2 = client.post("/api/v1/claims/extract", json={"document_id": doc_id})
    assert ext2.status_code == 200
    assert ext2.json()["evidence_links_created"] == 0
    assert ext2.json()["claims"][0]["claim_id"] == claim_id

    # 4. List & get claims
    list_claims = client.get(f"/api/v1/claims?document_id={doc_id}&page=1&page_size=10")
    assert list_claims.status_code == 200
    assert list_claims.json()["total"] >= 2

    get_claim = client.get(f"/api/v1/claims/{claim_id}")
    assert get_claim.status_code == 200
    assert get_claim.json()["claim_id"] == claim_id

    # 5. Review claim (approve/edit) — verification_status remains unverified!
    rev_claim = client.patch(
        f"/api/v1/claims/{claim_id}/review",
        json={
            "review_status": "approved",
            "reviewer_id": "researcher-01",
            "reviewer_note": "Span and attributes look accurate.",
        },
    )
    assert rev_claim.status_code == 200
    assert rev_claim.json()["review_status"] == "approved"
    assert rev_claim.json()["verification_status"] == "unverified"
    assert rev_claim.json()["reviewer_id"] == "researcher-01"

    # 6. List, get, and review evidence links
    links_resp = client.get(f"/api/v1/evidence/links?claim_id={claim_id}")
    assert links_resp.status_code == 200
    assert links_resp.json()["total"] >= 1
    link_id = links_resp.json()["items"][0]["link_id"]

    get_link = client.get(f"/api/v1/evidence/links/{link_id}")
    assert get_link.status_code == 200
    assert get_link.json()["link_id"] == link_id

    rev_link = client.patch(
        f"/api/v1/evidence/links/{link_id}/review",
        json={
            "review_status": "edited",
            "reviewer_id": "researcher-01",
            "relationship_type": "contextualizes",
            "reviewer_note": "Provides statistical context.",
        },
    )
    assert rev_link.status_code == 200
    assert rev_link.json()["review_status"] == "edited"
    assert rev_link.json()["relationship_type"] == "contextualizes"

    # 7. Invalid document reference returns structured 404
    bad_doc = client.post("/api/v1/claims/extract", json={"document_id": "DOC-NOPE"})
    assert bad_doc.status_code == 404
    assert bad_doc.json()["error_code"] == "DOCUMENT_NOT_FOUND"
