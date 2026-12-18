"""Evaluation interface for Claim & Evidence Extraction against gold datasets."""

from dataclasses import dataclass, field
from typing import Any

from sklearn.metrics import f1_score


@dataclass(frozen=True)
class GoldClaimAnnotation:
    """Gold-annotated claim and evidence expectation."""

    claim_text: str
    claim_type: str
    modality: str
    polarity: str
    quote_text: str
    relationship_type: str


@dataclass(frozen=True)
class GoldClaimSample:
    """Gold-annotated document/chunk for Sprint 3E evaluation."""

    document_id: str
    text: str
    language: str
    claims: list[GoldClaimAnnotation] = field(default_factory=list)
    dataset_source_type: str = "synthetic"


def _prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
    return round(p, 4), round(r, 4), round(f1, 4)


def evaluate_claims_on_gold(
    samples: list[GoldClaimSample],
    predict_fn,
) -> dict[str, Any]:
    """Evaluate claim extraction, classification, and evidence linking against gold annotations."""
    tp = 0
    fp = 0
    fn = 0
    y_type_true: list[str] = []
    y_type_pred: list[str] = []
    y_rel_true: list[str] = []
    y_rel_pred: list[str] = []
    span_exact = 0
    provenance_complete = 0
    total_gold = 0

    for sample in samples:
        pred_claims, pred_links = predict_fn(sample)
        total_gold += len(sample.claims)

        gold_by_text = {g.claim_text.strip().lower(): g for g in sample.claims}
        pred_by_text = {c.claim_text.strip().lower(): c for c in pred_claims}
        links_by_claim = {lnk.claim_id: lnk for lnk in pred_links}

        for g_key, g in gold_by_text.items():
            if g_key in pred_by_text:
                tp += 1
                pc = pred_by_text[g_key]
                y_type_true.append(g.claim_type)
                y_type_pred.append(pc.claim_type)
                lnk = links_by_claim.get(pc.claim_id)
                if lnk is not None:
                    y_rel_true.append(g.relationship_type)
                    y_rel_pred.append(lnk.relationship_type)
                    if lnk.quote_text.strip() == g.quote_text.strip():
                        span_exact += 1
                    if lnk.document_id and lnk.chunk_id and lnk.evidence_end_offset > lnk.evidence_start_offset:
                        provenance_complete += 1
            else:
                fn += 1

        for p_key in pred_by_text:
            if p_key not in gold_by_text:
                fp += 1

    precision, recall, f1 = _prf(tp, fp, fn)
    type_macro_f1 = (
        round(float(f1_score(y_type_true, y_type_pred, average="macro", zero_division=0)), 4)
        if y_type_true
        else 0.0
    )
    rel_macro_f1 = (
        round(float(f1_score(y_rel_true, y_rel_pred, average="macro", zero_division=0)), 4)
        if y_rel_true
        else 0.0
    )

    source_types = {s.dataset_source_type for s in samples}
    is_synthetic = source_types == {"synthetic"}

    return {
        "evaluation_scope": "synthetic_pipeline_evaluation" if is_synthetic else "gold_annotated_evaluation",
        "claim_precision": precision,
        "claim_recall": recall,
        "claim_f1": f1,
        "claim_type_macro_f1": type_macro_f1,
        "evidence_span_exact_match": round(span_exact / total_gold, 4) if total_gold > 0 else 0.0,
        "evidence_relationship_macro_f1": rel_macro_f1,
        "provenance_completeness_rate": round(provenance_complete / max(1, tp), 4),
        "limitations": [
            "Synthetic evaluation verifies pipeline behavior only and must not be claimed as real-world accuracy."
        ]
        if is_synthetic
        else [],
    }
