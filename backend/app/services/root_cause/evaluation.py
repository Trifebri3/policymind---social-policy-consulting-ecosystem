"""Scientific evaluation metrics for Root Cause Analysis against expert-annotated gold benchmarks."""

from dataclasses import dataclass, field
from typing import Any

from sklearn.metrics import cohen_kappa_score, f1_score, precision_recall_fscore_support

from app.services.retrieval.evaluation import _dcg


@dataclass(frozen=True)
class GoldRootCauseSample:
    """Expert-annotated gold Root Cause benchmark."""

    issue_id: str
    expected_factor_ids: list[str] = field(default_factory=list)
    factor_roles: dict[str, str] = field(default_factory=dict)  # entity_id -> role
    graded_relevance: dict[str, int] = field(default_factory=dict)
    dataset_source_type: str = "synthetic"


def evaluate_root_cause_on_gold(
    samples: list[GoldRootCauseSample],
    predict_fn,
    k: int = 10,
) -> dict[str, Any]:
    """Evaluate candidate identification P@K/R@K, role classification F1, traceability, and NDCG@K."""
    precisions: list[float] = []
    recalls: list[float] = []
    ndcgs: list[float] = []
    y_role_true: list[str] = []
    y_role_pred: list[str] = []
    total_candidates = 0
    traceable_candidates = 0

    for sample in samples:
        candidates = predict_fn(sample)
        pred_ids = [c.entity_id for c in candidates[:k]]
        gold_set = set(sample.expected_factor_ids)
        hits = [eid for eid in pred_ids if eid in gold_set]
        precisions.append(len(hits) / k if k > 0 else 0.0)
        recalls.append(len(hits) / len(gold_set) if gold_set else 0.0)

        actual_rels = [sample.graded_relevance.get(eid, 1 if eid in gold_set else 0) for eid in pred_ids]
        ideal_rels = sorted(
            [sample.graded_relevance.get(eid, 1) for eid in sample.expected_factor_ids],
            reverse=True,
        )[:k]
        idcg = _dcg(ideal_rels)
        ndcgs.append((_dcg(actual_rels) / idcg) if idcg > 0 else 0.0)

        for c in candidates:
            total_candidates += 1
            if c.supporting_relation_ids or c.evidence_links:
                traceable_candidates += 1
            if c.entity_id in sample.factor_roles:
                y_role_true.append(sample.factor_roles[c.entity_id])
                y_role_pred.append(c.factor_role)

    role_macro_f1 = (
        round(float(f1_score(y_role_true, y_role_pred, average="macro", zero_division=0)), 4)
        if y_role_true
        else 0.0
    )
    kappa = (
        round(float(cohen_kappa_score(y_role_true, y_role_pred)), 4)
        if len(set(y_role_true)) > 1
        else None
    )

    is_synthetic = {s.dataset_source_type for s in samples} == {"synthetic"}
    return {
        "evaluation_scope": "synthetic_pipeline_evaluation" if is_synthetic else "expert_gold_evaluation",
        "k": k,
        "precision_at_k": round(sum(precisions) / max(1, len(precisions)), 4),
        "recall_at_k": round(sum(recalls) / max(1, len(recalls)), 4),
        "ndcg_at_k": round(sum(ndcgs) / max(1, len(ndcgs)), 4),
        "factor_classification_macro_f1": role_macro_f1,
        "expert_agreement_cohens_kappa": kappa,
        "evidence_traceability_rate": round(traceable_candidates / max(1, total_candidates), 4),
    }
