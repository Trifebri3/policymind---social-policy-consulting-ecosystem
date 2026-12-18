"""Reciprocal Rank Fusion (RRF) combining dense and sparse rankings."""

from app.schemas.nlp.retrieval import RetrievalResultItem


def reciprocal_rank_fusion(
    dense_results: list[RetrievalResultItem],
    sparse_results: list[RetrievalResultItem],
    rrf_k: int = 60,
    top_k: int = 10,
) -> list[RetrievalResultItem]:
    """Fuse dense and sparse result lists via RRF(d) = sum(1 / (k + rank_r(d)))."""
    merged: dict[tuple[str, str], RetrievalResultItem] = {}
    rrf_scores: dict[tuple[str, str], float] = {}

    for item in dense_results:
        key = (item.record_id, item.content_type)
        rrf_scores[key] = rrf_scores.get(key, 0.0) + (1.0 / (rrf_k + item.rank))
        merged[key] = item.model_copy(update={"dense_rank": item.rank})

    for item in sparse_results:
        key = (item.record_id, item.content_type)
        rrf_scores[key] = rrf_scores.get(key, 0.0) + (1.0 / (rrf_k + item.rank))
        if key in merged:
            existing = merged[key]
            merged[key] = existing.model_copy(
                update={
                    "bm25_score": item.bm25_score,
                    "sparse_rank": item.rank,
                    "retrieval_source": "hybrid_rrf",
                }
            )
        else:
            merged[key] = item.model_copy(
                update={
                    "sparse_rank": item.rank,
                    "retrieval_source": "hybrid_rrf",
                }
            )

    ordered_keys = sorted(rrf_scores.keys(), key=lambda k: rrf_scores[k], reverse=True)[:top_k]
    final_items: list[RetrievalResultItem] = []
    for idx, key in enumerate(ordered_keys, start=1):
        rrf_val = round(rrf_scores[key], 6)
        item = merged[key]
        final_items.append(
            item.model_copy(
                update={
                    "rank": idx,
                    "score": rrf_val,
                    "rrf_score": rrf_val,
                    "retrieval_source": "hybrid_rrf",
                }
            )
        )
    return final_items
