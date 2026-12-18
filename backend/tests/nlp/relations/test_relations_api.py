"""Integration tests for Sprint 3D Relation Extraction API endpoints."""

from fastapi.testclient import TestClient


def test_api_relations_types_extract_list_get_and_review(client: TestClient):
    # 1. GET /relations/types
    types_resp = client.get("/api/v1/relations/types")
    assert types_resp.status_code == 200
    assert len(types_resp.json()["relations"]) >= 12

    # 2. Extract entities first via Sprint 3C API
    text = "Perubahan iklim dapat menyebabkan penurunan produktivitas."
    ent_resp = client.post(
        "/api/v1/entities/extract",
        json={"text": text, "document_id": "DOC-REL-API", "chunk_id": "CH-1", "language": "id"},
    )
    assert ent_resp.status_code == 200
    entities = ent_resp.json()["entities"]

    # 3. POST /relations/extract with empty entities returns 0 relations + warning
    empty_rel = client.post(
        "/api/v1/relations/extract",
        json={"text": text, "document_id": "DOC-REL-API", "chunk_id": "CH-1", "entities": []},
    )
    assert empty_rel.status_code == 200
    assert empty_rel.json()["relations"] == []
    assert any("No NER entities" in w for w in empty_rel.json()["warnings"])

    # 4. POST /relations/extract with NER entities
    rel_resp = client.post(
        "/api/v1/relations/extract",
        json={"text": text, "document_id": "DOC-REL-API", "chunk_id": "CH-1", "entities": entities},
    )
    assert rel_resp.status_code == 200
    rels = rel_resp.json()["relations"]
    assert len(rels) >= 1
    rel_id = rels[0]["relation_id"]
    assert rels[0]["predicate"] == "MAY_CONTRIBUTE_TO"
    assert rels[0]["modality"] == "possible"
    assert rels[0]["validation_status"] == "unvalidated"
    assert rels[0]["source_type"] == "extracted"

    # 5. GET /relations and GET /relations/{id}
    list_resp = client.get("/api/v1/relations?document_id=DOC-REL-API&page=1&page_size=10")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] >= 1

    get_resp = client.get(f"/api/v1/relations/{rel_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["relation_id"] == rel_id

    # 6. PATCH /relations/{id}/review
    rev_resp = client.patch(
        f"/api/v1/relations/{rel_id}/review",
        json={"validation_status": "reviewed", "reviewer_note": "Evidence verified."},
    )
    assert rev_resp.status_code == 200
    assert rev_resp.json()["validation_status"] == "reviewed"

    # 7. Missing relation returns structured 404
    missing = client.get("/api/v1/relations/REL-DOESNOTEXIST")
    assert missing.status_code == 404
    assert missing.json()["error_code"] == "RELATION_NOT_FOUND"
