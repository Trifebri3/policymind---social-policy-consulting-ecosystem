"""Tests for Qdrant dense semantic search and connection failure handling."""

from fastapi.testclient import TestClient


def test_semantic_search_indonesian_and_english_with_provenance(retrieval_client: TestClient):
    retrieval_client.post(
        "/api/v1/embeddings/generate",
        json={
            "items": [
                {
                    "record_id": "CHK-ID-1",
                    "content_type": "chunk",
                    "text": "Kekeringan pertanian dan gangguan irigasi menurunkan panen petani.",
                    "document_id": "DOC-ID-1",
                    "chunk_id": "CHK-ID-1",
                    "language": "id",
                    "domain": "food_security",
                    "source_type": "uploaded_document",
                    "validation_status": "approved",
                    "provenance": {"page": 4},
                },
                {
                    "record_id": "CHK-EN-1",
                    "content_type": "chunk",
                    "text": "School classroom construction improves rural literacy rates.",
                    "document_id": "DOC-EN-1",
                    "chunk_id": "CHK-EN-1",
                    "language": "en",
                    "domain": "education",
                    "source_type": "uploaded_document",
                    "validation_status": "approved",
                    "provenance": {"page": 7},
                },
            ]
        },
    )

    resp = retrieval_client.post(
        "/api/v1/retrieval/semantic",
        json={
            "query": "Mengapa panen petani menurun saat kekeringan irigasi?",
            "language": "id",
            "top_k": 5,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["retrieval_method"] == "dense_semantic"
    assert len(body["results"]) >= 1
    assert body["results"][0]["record_id"] == "CHK-ID-1"
    assert body["results"][0]["provenance"]["page"] == 4


def test_semantic_search_handles_unreachable_qdrant_gracefully(client: TestClient):
    # `client` uses unreachable Qdrant port 59997 and no sentence-transformers
    resp = client.post(
        "/api/v1/retrieval/semantic",
        json={"query": "ketahanan pangan", "top_k": 5},
    )
    assert resp.status_code in {500, 503}
    assert "error_code" in resp.json()
