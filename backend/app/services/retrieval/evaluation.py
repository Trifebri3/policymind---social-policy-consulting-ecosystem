"""Retrieval evaluation metrics: Recall@K, Precision@K, MRR, nDCG@K, Latency, Index Coverage."""

from collections.abc import Callable
from dataclasses import dataclass, field
import math
import time
from typing import Any


@dataclass(frozen=True)
class RetrievalQueryJudgment:
    """Human-judged query relevance ground truth."""

    query_id: str
    query: str
    relevant_ids: dict[str, int] = field(default_factory=dict)  # record_id -> graded relevance (>=1)
    dataset_source_type: str = "synthetic"


def _dcg(relevances: list[int]) -> float:
    return sum((2**rel - 1) / math.log2(idx + 2) for idx, rel in enumerate(relevances))


def evaluate_retrieval(
    judgments: list[RetrievalQueryJudgment],
    retrieve_fn: Callable[[str, int], list[str]],
    k: int = 10,
    total_corpus_size: int | None = None,
    indexed_count: int | None = None,
) -> dict[str, Any]:
    """Evaluate a retrieval function on Recall@K, Precision@K, MRR, nDCG@K, and latency."""
    if not judgments:
        return {
            "k": k,
            "query_count": 0,
            "recall_at_k": 0.0,
            "precision_at_k": 0.0,
            "mrr": 0.0,
            "ndcg_at_k": 0.0,
            "avg_latency_ms": 0.0,
            "index_coverage": None,
        }

    recalls: list[float] = []
    precisions: list[float] = []
    rrs: list[float] = []
    ndcgs: list[float] = []
    latencies: list[float] = []

    for j in judgments:
        t0 = time.perf_counter()
        retrieved = retrieve_fn(j.query, k)[:k]
        latencies.append((time.perf_counter() - t0) * 1000.0)

        rel_set = {rid for rid, grade in j.relevant_ids.items() if grade > 0}
        hits = [rid for rid in retrieved if rid in rel_set]

        recalls.append(len(hits) / len(rel_set) if rel_set else 0.0)
        precisions.append(len(hits) / k if k > 0 else 0.0)

        rr = 0.0
        for rank_idx, rid in enumerate(retrieved, start=1):
            if rid in rel_set:
                rr = 1.0 / rank_idx
                break
        rrs.append(rr)

        actual_rels = [j.relevant_ids.get(rid, 0) for rid in retrieved]
        ideal_rels = sorted([g for g in j.relevant_ids.values() if g > 0], reverse=True)[:k]
        idcg = _dcg(ideal_rels)
        ndcgs.append((_dcg(actual_rels) / idcg) if idcg > 0 else 0.0)

    coverage = (
        round(indexed_count / total_corpus_size, 4)
        if total_corpus_size and total_corpus_size > 0 and indexed_count is not None
        else None
    )

    source_types = {j.dataset_source_type for j in judgments}
    is_synthetic = source_types == {"synthetic"}

    return {
        "evaluation_scope": "synthetic_pipeline_evaluation" if is_synthetic else "gold_judged_evaluation",
        "k": k,
        "query_count": len(judgments),
        "recall_at_k": round(sum(recalls) / len(recalls), 4),
        "precision_at_k": round(sum(precisions) / len(precisions), 4),
        "mrr": round(sum(rrs) / len(rrs), 4),
        "ndcg_at_k": round(sum(ndcgs) / len(ndcgs), 4),
        "avg_latency_ms": round(sum(latencies) / len(latencies), 4),
        "index_coverage": coverage,
        "limitations": [
            "Synthetic relevance judgments verify retrieval evaluation mechanics only; human relevance judgments are required for real-world benchmarks."
        ]
        if is_synthetic
        else [],
    }


def compare_retrieval_configurations(
    judgments: list[RetrievalQueryJudgment],
    configurations: dict[str, Callable[[str, int], list[str]]],
    k: int = 10,
) -> dict[str, dict[str, Any]]:
    """Evaluate multiple retrieval configurations on identical queries and relevance judgments."""
    return {
        name: evaluate_retrieval(judgments, fn, k=k)
        for name, fn in configurations.items()
    }
