"""Tests for 4-layer Knowledge Base eligibility, publishing, and synthetic governance."""

from fastapi.testclient import TestClient

from app.services.knowledge_base.governance_service import check_publication_eligibility


def test_publication_eligibility_blocks_synthetic_and_unreviewed():
    syn = check_publication_eligibility(
        item_type="claim",
        source_type="synthetic",
        review_status="approved",
        verification_status="unverified",
        provenance={"document_id": "DOC-1"},
    )
    assert syn.eligible is False

    unrev = check_publication_eligibility(
        item_type="entity",
        source_type="extracted",
        review_status="unvalidated",
        verification_status="unverified",
        provenance={"document_id": "DOC-1"},
    )
    assert unrev.eligible is False


def test_api_knowledge_publish_workflow_and_hypothesis_claim(kb_client: TestClient):
    # 1. Extract and review a claim
    doc = kb_client.post(
        "/api/v1/documents/process",
        json={"text": "Deforestasi di wilayah hulu diduga meningkatkan risiko banjir di wilayah hilir.", "title": "Flood Brief"},
    ).json()["document"]
    clm = kb_client.post("/api/v1/claims/extract", json={"document_id": doc["document_id"]}).json()["claims"][0]

    # Unreviewed claim cannot be published
    fail_pub = kb_client.post(
        "/api/v1/knowledge/publish",
        json={"source_record_id": clm["claim_id"], "item_type": "claim", "reviewer_id": "editor-1"},
    )
    assert fail_pub.status_code == 422
    assert fail_pub.json()["error_code"] == "PUBLICATION_NOT_ELIGIBLE"

    # Approve claim review
    kb_client.patch(
        f"/api/v1/claims/{clm['claim_id']}/review",
        json={"review_status": "approved", "reviewer_id": "editor-1"},
    )

    # Publish as labeled hypothesis (verification_status remains unverified)
    pub = kb_client.post(
        "/api/v1/knowledge/publish",
        json={
            "source_record_id": clm["claim_id"],
            "item_type": "claim",
            "reviewer_id": "editor-1",
            "domain": "environment",
            "allow_hypothesis": True,
        },
    )
    assert pub.status_code == 200
    body = pub.json()
    assert body["knowledge_item"]["knowledge_layer"] == "trusted_knowledge"
    assert body["knowledge_item"]["publication_status"] == "published"
    assert body["knowledge_item"]["verification_status"] == "unverified"
    assert body["synchronization_status"] == "synced"
