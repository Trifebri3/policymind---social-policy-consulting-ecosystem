"""Integration tests for retrieval index management, unified API, and evaluation metrics."""

from fastapi.testclient import TestClient

from app.services.retrieval.evaluation import (
    RetrievalQueryJudgment,
    compare_retrieval_configurations,
    evaluate_retrieval,
)


def test_index_statistics_rebuild_and_unified_search(retrieval_client: TestClient):
    models_resp = retrieval_client.get("/api/v1/embeddings/models")
    assert models_resp.status_code == 200
    assert models_resp.json()["active_model_id"] == "multilingual-e5-small-v1"

    retrieval_client.post(
        "/api/v1/embeddings/generate",
        json={
            "items": [
                {
                    "record_id": "CHK-R1",
                    "content_type": "chunk",
                    "text": "Penyebab banjir perkotaan adalah drainase tersumbat.",
                    "document_id": "DOC-R1",
                    "chunk_id": "CHK-R1",
                    "language": "id",
                    "domain": "environment",
                    "source_type": "uploaded_document",
                    "validation_status": "approved",
                }
            ]
        },
    )

    stats = retrieval_client.get("/api/v1/retrieval/index/statistics")
    assert stats.status_code == 200
    assert stats.json()["total_relational_embeddings"] == 1
    assert stats.json()["qdrant_points_count"] == 1

    rebuild = retrieval_client.post("/api/v1/retrieval/index/rebuild", json={"recreate_collection": True})
    assert rebuild.status_code == 200
    assert rebuild.json()["reindexed_count"] == 1

    search = retrieval_client.post(
        "/api/v1/retrieval/search",
        json={
            "query": "Penyebab banjir di kawasan perkotaan",
            "language": "id",
            "content_types": ["chunk"],
            "filters": {"domains": ["environment"], "validation_status": ["approved"]},
            "retrieval": {"semantic": True, "keyword": True, "rerank": True},
            "top_k": 5,
        },
    )
    assert search.status_code == 200
    body = search.json()
    assert body["processed_query"]["intent"] == "causal_research"
    assert len(body["results"]) == 1


def test_retrieval_evaluation_metrics_and_comparison():
    judgments = [
        RetrievalQueryJudgment(
            query_id="Q1",
            query="flood drainage",
            relevant_ids={"D1": 2, "D2": 1},
            dataset_source_type="synthetic",
        )
    ]

    bm25_fn = lambda q, k: ["D2", "D3"]
    hybrid_fn = lambda q, k: ["D1", "D2"]

    comparison = compare_retrieval_configurations(
        judgments,
        {"bm25": bm25_fn, "hybrid": hybrid_fn},
        k=2,
    )
    assert comparison["hybrid"]["recall_at_k"] == 1.0
    assert comparison["hybrid"]["mrr"] == 1.0
    assert comparison["hybrid"]["ndcg_at_k"] == 1.0
    assert comparison["bm25"]["recall_at_k"] == 0.5

    single = evaluate_retrieval(judgments, hybrid_fn, k=2, total_corpus_size=10, indexed_count=10)
    assert single["index_coverage"] == 1.0
