"""NER evaluation metrics for human-annotated gold datasets."""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from app.nlp.ner.entity_extractor import EntityExtractor


@dataclass(frozen=True)
class GoldEntitySpan:
    """Human-annotated gold entity span."""

    text: str
    entity_type: str
    start_offset: int
    end_offset: int
    normalized_name: str | None = None


@dataclass(frozen=True)
class GoldDocumentSample:
    """Gold-annotated document or chunk for NER evaluation."""

    document_id: str
    text: str
    language: str
    entities: list[GoldEntitySpan] = field(default_factory=list)
    dataset_source_type: str = "synthetic"


def _prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return round(precision, 4), round(recall, 4), round(f1, 4)


def evaluate_ner_on_gold(
    samples: list[GoldDocumentSample],
    extractor: EntityExtractor,
    language_filter: str | None = None,
    method_filter: str | None = None,
) -> dict[str, Any]:
    """Evaluate NER extraction on gold-annotated samples (exact span + entity_type match)."""
    filtered = [s for s in samples if not language_filter or s.language == language_filter]

    tp = 0
    fp = 0
    fn = 0
    exact_span_matches = 0
    total_gold = 0

    norm_total = 0
    norm_correct = 0

    class_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})
    by_language: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})

    for sample in filtered:
        result = extractor.extract(
            text=sample.text,
            document_id=sample.document_id,
            chunk_id=f"{sample.document_id}-CH-01",
            language=sample.language,
        )
        preds = result.entities
        if method_filter:
            preds = [p for p in preds if p.extraction_method == method_filter]

        gold_map = {(g.start_offset, g.end_offset, g.entity_type): g for g in sample.entities}
        pred_map = {(p.start_offset, p.end_offset, p.entity_type): p for p in preds}

        gold_spans_only = {(g.start_offset, g.end_offset) for g in sample.entities}
        pred_spans_only = {(p.start_offset, p.end_offset) for p in preds}
        exact_span_matches += len(gold_spans_only & pred_spans_only)
        total_gold += len(sample.entities)

        for key, g in gold_map.items():
            if key in pred_map:
                tp += 1
                class_counts[g.entity_type]["tp"] += 1
                by_language[sample.language]["tp"] += 1
                if g.normalized_name is not None:
                    norm_total += 1
                    if pred_map[key].normalized_name.lower() == g.normalized_name.lower():
                        norm_correct += 1
            else:
                fn += 1
                class_counts[g.entity_type]["fn"] += 1
                by_language[sample.language]["fn"] += 1

        for key, p in pred_map.items():
            if key not in gold_map:
                fp += 1
                class_counts[p.entity_type]["fp"] += 1
                by_language[sample.language]["fp"] += 1

    precision, recall, f1 = _prf(tp, fp, fn)
    per_class = {
        cls: {
            "precision": _prf(c["tp"], c["fp"], c["fn"])[0],
            "recall": _prf(c["tp"], c["fp"], c["fn"])[1],
            "f1": _prf(c["tp"], c["fp"], c["fn"])[2],
            "support": c["tp"] + c["fn"],
        }
        for cls, c in sorted(class_counts.items())
    }
    lang_metrics = {
        lang: {
            "precision": _prf(c["tp"], c["fp"], c["fn"])[0],
            "recall": _prf(c["tp"], c["fp"], c["fn"])[1],
            "f1": _prf(c["tp"], c["fp"], c["fn"])[2],
        }
        for lang, c in sorted(by_language.items())
    }

    source_types = {s.dataset_source_type for s in filtered}
    is_synthetic = source_types == {"synthetic"}

    return {
        "evaluation_scope": "synthetic_pipeline_evaluation" if is_synthetic else "gold_annotated_evaluation",
        "sample_count": len(filtered),
        "entity_precision": precision,
        "entity_recall": recall,
        "entity_f1": f1,
        "exact_span_match_rate": round(exact_span_matches / total_gold, 4) if total_gold > 0 else 0.0,
        "normalization_accuracy": round(norm_correct / norm_total, 4) if norm_total > 0 else None,
        "per_class_metrics": per_class,
        "by_language": lang_metrics,
        "limitations": [
            "Synthetic evaluation verifies span extraction and normalization mechanics; human-annotated gold data is required for real-world NER claims."
        ]
        if is_synthetic
        else [],
    }


def evaluate_resolution_precision(
    predicted_links: list[tuple[str, str]],
    gold_equivalent_pairs: set[tuple[str, str]],
) -> float:
    """Compute precision of predicted entity resolution candidate pairs against gold pairs."""
    if not predicted_links:
        return 0.0
    normalized_gold = {tuple(sorted(pair)) for pair in gold_equivalent_pairs}
    correct = sum(1 for a, b in predicted_links if tuple(sorted((a, b))) in normalized_gold)
    return round(correct / len(predicted_links), 4)
