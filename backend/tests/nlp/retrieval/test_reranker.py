"""Tests for Cross-Encoder reranker interface and unavailable-model fallback."""

from fastapi.testclient import TestClient

from app.schemas.nlp.retrieval import RetrievalResultItem
from app.services.retrieval.reranker import CrossEncoderReranker


def test_reranker_fallback_when_unavailable():
    reranker = CrossEncoderReranker()
    candidates = [
        RetrievalResultItem(
            record_id=f"R-{i}", content_type="chunk", document_id="D1",
            content=f"Candidate text {i}", rank=i, score=1.0 / i,
            retrieval_source="hybrid_rrf", language="en",
            source_type="uploaded_document", validation_status="approved",
        )
        for i in range(1, 5)
    ]
    if not reranker.status()["available"]:
        out, warning = reranker.rerank("query", candidates, top_k=2)
        assert len(out) == 2
        assert warning is not None


def test_api_rerank_endpoint(retrieval_client: TestClient):
    resp = retrieval_client.post(
        "/api/v1/retrieval/rerank",
        json={
            "query": "kekeringan lahan",
            "candidates": [
                {
                    "record_id": "C1", "content_type": "chunk", "document_id": "D1",
                    "content": "Kekeringan lahan menurunkan panen.", "initial_rank": 1, "initial_score": 0.9,
                    "language": "id", "source_type": "uploaded_document", "validation_status": "approved",
                }
            ],
            "top_k": 5,
        },
    )
    assert resp.status_code == 200
    assert len(resp.json()["results"]) == 1
