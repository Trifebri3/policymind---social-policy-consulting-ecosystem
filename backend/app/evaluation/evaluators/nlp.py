"""NLP Evaluator: Classification, NER exact-span, Relation extraction, Attribution & Leakage check."""

from typing import Any


def _safe_div(num: float, den: float) -> float:
    return round(num / den, 4) if den > 0 else 0.0


def evaluate_multilabel_classification(
    y_true: list[set[str]],
    y_pred: list[set[str]],
) -> dict[str, float]:
    """Compute precision, recall, macro_f1, micro_f1, weighted_f1, and hamming_loss."""
    if not y_true or len(y_true) != len(y_pred):
        return {
            "classification_precision": 0.0,
            "classification_recall": 0.0,
            "macro_f1": 0.0,
            "micro_f1": 0.0,
            "weighted_f1": 0.0,
            "hamming_loss": 0.0,
        }

    labels = sorted({lbl for s in y_true for lbl in s} | {lbl for s in y_pred for lbl in s})
    if not labels:
        return {
            "classification_precision": 1.0,
            "classification_recall": 1.0,
            "macro_f1": 1.0,
            "micro_f1": 1.0,
            "weighted_f1": 1.0,
            "hamming_loss": 0.0,
        }

    precisions, recalls, f1s, supports = [], [], [], []
    total_tp = total_fp = total_fn = 0
    wrong_cells = 0

    for lbl in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred) if lbl in t and lbl in p)
        fp = sum(1 for t, p in zip(y_true, y_pred) if lbl not in t and lbl in p)
        fn = sum(1 for t, p in zip(y_true, y_pred) if lbl in t and lbl not in p)
        sup = sum(1 for t in y_true if lbl in t)

        total_tp += tp
        total_fp += fp
        total_fn += fn
        wrong_cells += fp + fn

        pr = _safe_div(tp, tp + fp)
        rc = _safe_div(tp, tp + fn)
        f1 = _safe_div(2 * pr * rc, pr + rc)
        precisions.append(pr)
        recalls.append(rc)
        f1s.append(f1)
        supports.append(sup)

    macro_p = round(sum(precisions) / len(labels), 4)
    macro_r = round(sum(recalls) / len(labels), 4)
    macro_f1 = round(sum(f1s) / len(labels), 4)

    micro_p = _safe_div(total_tp, total_tp + total_fp)
    micro_r = _safe_div(total_tp, total_tp + total_fn)
    micro_f1 = _safe_div(2 * micro_p * micro_r, micro_p + micro_r)

    total_sup = sum(supports)
    weighted_f1 = _safe_div(sum(f * s for f, s in zip(f1s, supports)), total_sup)
    hamming = _safe_div(wrong_cells, len(y_true) * len(labels))

    return {
        "classification_precision": macro_p,
        "classification_recall": macro_r,
        "macro_f1": macro_f1,
        "micro_f1": micro_f1,
        "weighted_f1": weighted_f1,
        "hamming_loss": hamming,
    }


def evaluate_exact_spans(
    gold_spans: list[tuple[int, int, str]],
    pred_spans: list[tuple[int, int, str]],
) -> dict[str, float]:
    """Compute exact-span NER precision, recall, and F1."""
    gold_set = set(gold_spans)
    pred_set = set(pred_spans)
    if not gold_set and not pred_set:
        return {"ner_precision": 1.0, "ner_recall": 1.0, "ner_exact_span_f1": 1.0}
    tp = len(gold_set & pred_set)
    pr = _safe_div(tp, len(pred_set))
    rc = _safe_div(tp, len(gold_set))
    f1 = _safe_div(2 * pr * rc, pr + rc)
    return {"ner_precision": pr, "ner_recall": rc, "ner_exact_span_f1": f1}


def evaluate_relations(
    gold_triples: list[tuple[str, str, str]],
    pred_triples: list[tuple[str, str, str]],
) -> dict[str, float]:
    """Compute exact relation triple precision, recall, and F1."""
    gold_set = set(gold_triples)
    pred_set = set(pred_triples)
    if not gold_set and not pred_set:
        return {"relation_precision": 1.0, "relation_recall": 1.0, "relation_f1": 1.0}
    tp = len(gold_set & pred_set)
    pr = _safe_div(tp, len(pred_set))
    rc = _safe_div(tp, len(gold_set))
    f1 = _safe_div(2 * pr * rc, pr + rc)
    return {"relation_precision": pr, "relation_recall": rc, "relation_f1": f1}


def check_data_leakage(
    train_samples: list[dict[str, Any]],
    test_samples: list[dict[str, Any]],
) -> dict[str, Any]:
    """Detect document-group or exact-text overlap between train and test splits."""
    train_groups = {s.get("document_group_id") for s in train_samples if s.get("document_group_id")}
    test_groups = {s.get("document_group_id") for s in test_samples if s.get("document_group_id")}
    group_overlap = sorted(train_groups & test_groups)

    train_texts = {str(s.get("text", "")).strip().lower() for s in train_samples if s.get("text")}
    test_texts = {str(s.get("text", "")).strip().lower() for s in test_samples if s.get("text")}
    text_overlap_count = len(train_texts & test_texts)

    return {
        "leakage_detected": bool(group_overlap or text_overlap_count > 0),
        "overlapping_document_groups": group_overlap,
        "overlapping_text_count": text_overlap_count,
    }


def evaluate_nlp_samples(samples: list[dict[str, Any]]) -> dict[str, float]:
    """Run aggregate NLP evaluation across benchmark samples."""
    if not samples:
        return {
            "classification_precision": 0.0,
            "classification_recall": 0.0,
            "macro_f1": 0.0,
            "micro_f1": 0.0,
            "weighted_f1": 0.0,
            "hamming_loss": 0.0,
            "ner_exact_span_f1": 0.0,
            "relation_f1": 0.0,
            "evidence_attribution_accuracy": 0.0,
        }

    y_true = [set(s.get("gold_labels", [])) for s in samples]
    y_pred = [set(s.get("pred_labels", [])) for s in samples]
    cls_metrics = evaluate_multilabel_classification(y_true, y_pred)

    gold_spans = [tuple(x) for s in samples for x in s.get("gold_spans", [])]
    pred_spans = [tuple(x) for s in samples for x in s.get("pred_spans", [])]
    ner_metrics = evaluate_exact_spans(gold_spans, pred_spans)  # type: ignore[arg-type]

    gold_rels = [tuple(x) for s in samples for x in s.get("gold_relations", [])]
    pred_rels = [tuple(x) for s in samples for x in s.get("pred_relations", [])]
    rel_metrics = evaluate_relations(gold_rels, pred_rels)  # type: ignore[arg-type]

    attr_matches = sum(
        1 for s in samples if s.get("gold_source_id") and s.get("gold_source_id") == s.get("pred_source_id")
    )
    attr_total = sum(1 for s in samples if s.get("gold_source_id"))
    attr_acc = _safe_div(attr_matches, attr_total) if attr_total > 0 else 1.0

    return {
        **cls_metrics,
        "ner_exact_span_f1": ner_metrics["ner_exact_span_f1"],
        "relation_f1": rel_metrics["relation_f1"],
        "evidence_attribution_accuracy": attr_acc,
    }
