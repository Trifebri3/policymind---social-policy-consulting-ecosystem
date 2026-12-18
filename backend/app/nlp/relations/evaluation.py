"""Evaluation metrics for relation extraction against human-annotated gold datasets."""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from app.schemas.nlp.entity import EntityRecordSchema
from app.schemas.nlp.relation import ExtractedRelationSchema


@dataclass(frozen=True)
class GoldRelationLink:
    """Gold-annotated semantic relation between two entities."""

    subject_entity_id: str
    predicate: str
    object_entity_id: str
    modality: str = "certain"
    negation: bool = False
    evidence_text: str | None = None


@dataclass(frozen=True)
class GoldRelationSample:
    """Gold-annotated document/chunk for relation evaluation."""

    document_id: str
    text: str
    language: str
    entities: list[EntityRecordSchema] = field(default_factory=list)
    relations: list[GoldRelationLink] = field(default_factory=list)
    dataset_source_type: str = "synthetic"


def _prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
    return round(p, 4), round(r, 4), round(f1, 4)


def evaluate_relations_on_gold(
    samples: list[GoldRelationSample],
    extract_fn,
    language_filter: str | None = None,
) -> dict[str, Any]:
    """Evaluate relation extraction on gold-annotated samples."""
    filtered = [s for s in samples if not language_filter or s.language == language_filter]

    tp = 0
    fp = 0
    fn = 0
    pair_tp = 0
    total_gold = 0
    total_pred = 0

    pred_acc_correct = 0
    mod_correct = 0
    neg_correct = 0
    ev_correct = 0
    matched_count = 0

    by_lang: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})
    by_rel_type: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})

    for sample in filtered:
        preds: list[ExtractedRelationSchema] = extract_fn(sample)
        total_gold += len(sample.relations)
        total_pred += len(preds)

        gold_triples = {(g.subject_entity_id, g.predicate, g.object_entity_id): g for g in sample.relations}
        pred_triples = {(p.subject_entity_id, p.predicate, p.object_entity_id): p for p in preds}

        gold_pairs = {(g.subject_entity_id, g.object_entity_id): g for g in sample.relations}
        pred_pairs = {(p.subject_entity_id, p.object_entity_id): p for p in preds}
        pair_tp += len(set(gold_pairs.keys()) & set(pred_pairs.keys()))

        for pair_key, g in gold_pairs.items():
            if pair_key in pred_pairs:
                p = pred_pairs[pair_key]
                matched_count += 1
                if p.predicate == g.predicate:
                    pred_acc_correct += 1
                if p.modality == g.modality:
                    mod_correct += 1
                if p.negation == g.negation:
                    neg_correct += 1
                if g.evidence_text is None or g.evidence_text.strip() in p.evidence_text:
                    ev_correct += 1

        for key, g in gold_triples.items():
            if key in pred_triples:
                tp += 1
                by_lang[sample.language]["tp"] += 1
                by_rel_type[g.predicate]["tp"] += 1
            else:
                fn += 1
                by_lang[sample.language]["fn"] += 1
                by_rel_type[g.predicate]["fn"] += 1

        for key, p in pred_triples.items():
            if key not in gold_triples:
                fp += 1
                by_lang[sample.language]["fp"] += 1
                by_rel_type[p.predicate]["fp"] += 1

    precision, recall, f1 = _prf(tp, fp, fn)
    source_types = {s.dataset_source_type for s in filtered}
    is_synthetic = source_types == {"synthetic"}

    return {
        "evaluation_scope": "synthetic_pipeline_evaluation" if is_synthetic else "gold_annotated_evaluation",
        "sample_count": len(filtered),
        "relation_precision": precision,
        "relation_recall": recall,
        "relation_f1": f1,
        "exact_entity_pair_match": round(pair_tp / total_gold, 4) if total_gold > 0 else 0.0,
        "predicate_classification_accuracy": round(pred_acc_correct / matched_count, 4) if matched_count > 0 else 0.0,
        "modality_detection_accuracy": round(mod_correct / matched_count, 4) if matched_count > 0 else 0.0,
        "negation_detection_accuracy": round(neg_correct / matched_count, 4) if matched_count > 0 else 0.0,
        "evidence_attribution_accuracy": round(ev_correct / matched_count, 4) if matched_count > 0 else 0.0,
        "by_language": {
            lang: {
                "precision": _prf(c["tp"], c["fp"], c["fn"])[0],
                "recall": _prf(c["tp"], c["fp"], c["fn"])[1],
                "f1": _prf(c["tp"], c["fp"], c["fn"])[2],
            }
            for lang, c in sorted(by_lang.items())
        },
        "by_relation_type": {
            rtype: {
                "precision": _prf(c["tp"], c["fp"], c["fn"])[0],
                "recall": _prf(c["tp"], c["fp"], c["fn"])[1],
                "f1": _prf(c["tp"], c["fp"], c["fn"])[2],
            }
            for rtype, c in sorted(by_rel_type.items())
        },
        "limitations": [
            "Synthetic evaluation verifies pattern, modality, negation, and offset mechanics; human-annotated gold data is required for real-world claims."
        ]
        if is_synthetic
        else [],
    }
