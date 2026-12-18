"""Tests for governance filtering and synthetic data isolation."""

from fastapi.testclient import TestClient


def test_governance_filters_isolate_synthetic_and_unvalidated_by_default(retrieval_client: TestClient):
    retrieval_client.post(
        "/api/v1/embeddings/generate",
        json={
            "items": [
                {
                    "record_id": "CHK-APP",
                    "content_type": "chunk",
                    "text": "Ketahanan pangan daerah meningkat dengan irigasi.",
                    "document_id": "DOC-APP",
                    "chunk_id": "CHK-APP",
                    "language": "id",
                    "domain": "food_security",
                    "source_type": "uploaded_document",
                    "validation_status": "approved",
                },
                {
                    "record_id": "CHK-UNVAL",
                    "content_type": "chunk",
                    "text": "Ketahanan pangan daerah belum tervalidasi.",
                    "document_id": "DOC-UNVAL",
                    "chunk_id": "CHK-UNVAL",
                    "language": "id",
                    "domain": "food_security",
                    "source_type": "uploaded_document",
                    "validation_status": "unvalidated",
                },
                {
                    "record_id": "CHK-SYN",
                    "content_type": "chunk",
                    "text": "Ketahanan pangan sintetis untuk pengujian.",
                    "document_id": "DOC-SYN",
                    "chunk_id": "CHK-SYN",
                    "language": "id",
                    "domain": "food_security",
                    "source_type": "synthetic",
                    "validation_status": "approved",
                },
            ]
        },
    )

    # Default search excludes synthetic and unvalidated
    default_resp = retrieval_client.post(
        "/api/v1/retrieval/search",
        json={"query": "ketahanan pangan", "top_k": 10},
    )
    assert default_resp.status_code == 200
    ids_default = [r["record_id"] for r in default_resp.json()["results"]]
    assert ids_default == ["CHK-APP"]

    # Explicit internal testing filter includes synthetic and unvalidated
    all_resp = retrieval_client.post(
        "/api/v1/retrieval/search",
        json={
            "query": "ketahanan pangan",
            "filters": {"include_synthetic": True, "include_unvalidated": True},
            "top_k": 10,
        },
    )
    assert all_resp.status_code == 200
    ids_all = {r["record_id"] for r in all_resp.json()["results"]}
    assert ids_all == {"CHK-APP", "CHK-UNVAL", "CHK-SYN"}
