"""Tests for Transactional Outbox synchronization, retries, and idempotency."""

from fastapi.testclient import TestClient

from app.schemas.nlp.graph import GraphNodeSchema
from app.services.graph.graph_repository import GraphRepositoryError, InMemoryGraphRepository


class FailingGraphRepository(InMemoryGraphRepository):
    def upsert_node(self, node: GraphNodeSchema) -> GraphNodeSchema:
        raise GraphRepositoryError("Simulated Neo4j transient failure")


def test_outbox_records_failure_and_does_not_claim_synced(kb_client: TestClient):
    # Inject failing graph repo
    kb_client.app.state.graph_repo = FailingGraphRepository()

    doc = kb_client.post(
        "/api/v1/documents/process",
        json={"text": "Perubahan iklim memengaruhi ketahanan pangan.", "title": "Climate Doc"},
    ).json()["document"]

    pub = kb_client.post(
        "/api/v1/knowledge/publish",
        json={"source_record_id": doc["document_id"], "item_type": "document", "reviewer_id": "admin-1"},
    )
    assert pub.status_code == 200
    body = pub.json()
    assert body["synchronization_status"] == "failed"
    assert "Simulated Neo4j transient failure" in (body["sync_error"] or "")

    sync_resp = kb_client.get("/api/v1/knowledge/sync-status")
    assert sync_resp.status_code == 200
    assert sync_resp.json()["counts_by_status"].get("failed", 0) >= 1
