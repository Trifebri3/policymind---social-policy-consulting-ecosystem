"""Tests for Hybrid Search, Reciprocal Rank Fusion (RRF), and deduplication."""

from fastapi.testclient import TestClient

from app.schemas.nlp.retrieval import RetrievalResultItem
from app.services.retrieval.rank_fusion import reciprocal_rank_fusion


def test_rrf_fuses_and_deduplicates_ranks():
    dense = [
        RetrievalResultItem(
            record_id="A", content_type="chunk", document_id="D1", content="alpha",
            rank=1, score=0.9, retrieval_source="dense_qdrant", language="id",
            source_type="uploaded_document", validation_status="approved",
        ),
        RetrievalResultItem(
            record_id="B", content_type="chunk", document_id="D2", content="beta",
            rank=2, score=0.8, retrieval_source="dense_qdrant", language="id",
            source_type="uploaded_document", validation_status="approved",
        ),
    ]
    sparse = [
        RetrievalResultItem(
            record_id="B", content_type="chunk", document_id="D2", content="beta",
            rank=1, score=5.5, bm25_score=5.5, retrieval_source="sparse_bm25", language="id",
            source_type="uploaded_document", validation_status="approved",
        ),
    ]

    fused = reciprocal_rank_fusion(dense, sparse, rrf_k=60, top_k=5)
    assert len(fused) == 2
    assert fused[0].record_id == "B"  # Appeared in both lists (rank 2 + rank 1)
    assert fused[0].dense_rank == 2
    assert fused[0].sparse_rank == 1
    assert fused[0].rrf_score is not None


def test_api_hybrid_search(retrieval_client: TestClient):
    retrieval_client.post(
        "/api/v1/embeddings/generate",
        json={
            "items": [
                {
                    "record_id": "EVD-1",
                    "content_type": "evidence",
                    "text": "Rehabilitasi irigasi meningkatkan ketahanan pangan petani.",
                    "document_id": "DOC-H1",
                    "chunk_id": "CHK-1",
                    "language": "id",
                    "domain": "food_security",
                    "source_type": "uploaded_document",
                    "validation_status": "approved",
                }
            ]
        },
    )
    resp = retrieval_client.post(
        "/api/v1/retrieval/hybrid",
        json={"query": "ketahanan pangan irigasi", "top_k": 5},
    )
    assert resp.status_code == 200
    assert resp.json()["retrieval_method"] == "hybrid_rrf"
    assert resp.json()["results"][0]["record_id"] == "EVD-1"
