"""Integration tests for Knowledge Base and Knowledge Graph APIs."""

from fastapi.testclient import TestClient


def test_api_knowledge_stats_queue_and_graph_queries(kb_client: TestClient):
    # 1. Extract entities & relation, review them, and publish relation
    text = "Perubahan iklim dapat menyebabkan penurunan produktivitas."
    ent_resp = kb_client.post(
        "/api/v1/entities/extract",
        json={"text": text, "document_id": "DOC-G1", "chunk_id": "CH-1", "language": "id"},
    )
    entities = ent_resp.json()["entities"]
    for e in entities:
        kb_client.patch(f"/api/v1/entities/{e['entity_id']}/review", json={"validation_status": "reviewed"})

    rel_resp = kb_client.post(
        "/api/v1/relations/extract",
        json={"text": text, "document_id": "DOC-G1", "chunk_id": "CH-1", "entities": entities},
    )
    rel_id = rel_resp.json()["relations"][0]["relation_id"]
    kb_client.patch(f"/api/v1/relations/{rel_id}/review", json={"validation_status": "reviewed"})

    pub_rel = kb_client.post(
        "/api/v1/knowledge/publish",
        json={"source_record_id": rel_id, "item_type": "relation", "reviewer_id": "curator-1"},
    )
    assert pub_rel.status_code == 200
    assert pub_rel.json()["synchronization_status"] == "synced"

    # 2. Knowledge statistics & review queue
    stats = kb_client.get("/api/v1/knowledge/statistics")
    assert stats.status_code == 200
    assert stats.json()["candidate_entities_count"] >= 2

    queue = kb_client.get("/api/v1/knowledge/review-queue")
    assert queue.status_code == 200

    # 3. Graph APIs
    g_stats = kb_client.get("/api/v1/graph/statistics")
    assert g_stats.status_code == 200
    assert g_stats.json()["node_count"] == 2
    assert g_stats.json()["relationship_count"] == 1

    nodes = kb_client.get("/api/v1/graph/nodes")
    assert nodes.status_code == 200
    node_id = nodes.json()["items"][0]["id"]

    nbr = kb_client.get(f"/api/v1/graph/neighborhood/{node_id}")
    assert nbr.status_code == 200
    assert len(nbr.json()["relationships"]) == 1

    q = kb_client.post(
        "/api/v1/graph/query",
        json={"query_type": "nodes_by_type", "node_type": "Cause", "validation_status": "approved"},
    )
    assert q.status_code == 200
    assert len(q.json()["nodes"]) == 1
