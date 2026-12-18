"""Tests for BM25 lexical retrieval preserving specific codes and identifiers."""

from fastapi.testclient import TestClient


def test_bm25_preserves_sdg_and_policy_codes(retrieval_client: TestClient):
    retrieval_client.post(
        "/api/v1/embeddings/generate",
        json={
            "items": [
                {
                    "record_id": "CLM-SDG61",
                    "content_type": "claim",
                    "text": "Program PRG-01 mendukung SDG 6.1 untuk akses air minum aman sesuai PP No. 12.",
                    "document_id": "DOC-POL-1",
                    "chunk_id": "CHK-1",
                    "language": "id",
                    "domain": "health",
                    "source_type": "uploaded_document",
                    "validation_status": "approved",
                },
                {
                    "record_id": "CLM-OTHER",
                    "content_type": "claim",
                    "text": "Pembangunan jalan tol mempercepat distribusi logistik regional.",
                    "document_id": "DOC-POL-2",
                    "chunk_id": "CHK-2",
                    "language": "id",
                    "domain": "economy",
                    "source_type": "uploaded_document",
                    "validation_status": "approved",
                },
            ]
        },
    )

    resp = retrieval_client.post(
        "/api/v1/retrieval/keyword",
        json={"query": "SDG 6.1 akses air minum aman", "top_k": 5},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["retrieval_method"] == "sparse_bm25"
    assert len(body["results"]) == 1
    assert body["results"][0]["record_id"] == "CLM-SDG61"
    assert body["results"][0]["bm25_score"] > 0
