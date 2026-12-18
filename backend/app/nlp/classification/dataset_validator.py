"""Dataset validation, deduplication, and label imbalance auditing."""

from collections import Counter
import hashlib

from app.nlp.classification.label_registry import LabelRegistry, UnknownLabelError
from app.schemas.nlp.classification import ClassificationSample, DatasetValidationReport

ALLOWED_LANGUAGES = {"id", "en", "unknown"}


def validate_dataset(
    samples: list[ClassificationSample],
    registry: LabelRegistry,
    dataset_version: str = "unknown",
) -> tuple[list[ClassificationSample], DatasetValidationReport]:
    """Validate samples for missing/empty text, invalid labels, duplicates, and label imbalance."""
    missing_text_count = 0
    empty_text_count = 0
    invalid_label_count = 0
    empty_label_count = 0
    duplicate_count = 0
    invalid_language_count = 0

    seen_hashes: set[str] = set()
    usable: list[ClassificationSample] = []
    lang_dist: Counter[str] = Counter()
    label_dist: Counter[str] = Counter({name: 0 for name in registry.label_names})
    warnings: list[str] = []

    for sample in samples:
        if sample.text is None:
            missing_text_count += 1
            continue
        if not sample.text.strip():
            empty_text_count += 1
            continue

        norm_text = " ".join(sample.text.lower().split())
        text_hash = hashlib.sha256(norm_text.encode("utf-8")).hexdigest()
        if text_hash in seen_hashes:
            duplicate_count += 1
            continue
        seen_hashes.add(text_hash)

        if not sample.labels:
            empty_label_count += 1
            continue

        try:
            validated_labels = registry.validate_labels(sample.labels)
        except UnknownLabelError:
            invalid_label_count += 1
            continue

        if not validated_labels:
            empty_label_count += 1
            continue

        lang = (sample.language or "unknown").strip().lower()
        if lang not in ALLOWED_LANGUAGES:
            invalid_language_count += 1
            lang = "unknown"

        cleaned = sample.model_copy(update={"labels": validated_labels, "language": lang})
        usable.append(cleaned)
        lang_dist[lang] += 1
        for lbl in validated_labels:
            label_dist[lbl] += 1

    counts = [c for c in label_dist.values() if c > 0]
    imbalance_ratio = round(max(counts) / min(counts), 3) if counts and min(counts) > 0 else None
    zero_labels = [lbl for lbl, cnt in label_dist.items() if cnt == 0]
    if zero_labels:
        warnings.append(f"Labels with 0 samples: {', '.join(zero_labels)}")
    if imbalance_ratio and imbalance_ratio > 3.0:
        warnings.append(f"Label imbalance ratio is {imbalance_ratio} (> 3.0).")
    if duplicate_count > 0:
        warnings.append(f"Removed {duplicate_count} duplicate sample(s) during validation.")

    source_types = {s.source_type for s in usable}
    source_type = next(iter(source_types)) if len(source_types) == 1 else "mixed"
    if source_type == "synthetic":
        warnings.append(
            "Dataset source_type is 'synthetic'; metrics reflect pipeline verification only, not real-world accuracy."
        )

    is_valid = len(usable) > 0 and invalid_label_count == 0
    report = DatasetValidationReport(
        dataset_version=dataset_version,
        source_type=source_type,
        total_samples=len(samples),
        usable_samples=len(usable),
        missing_text_count=missing_text_count,
        empty_text_count=empty_text_count,
        invalid_label_count=invalid_label_count,
        empty_label_count=empty_label_count,
        duplicate_count=duplicate_count,
        invalid_language_count=invalid_language_count,
        language_distribution=dict(lang_dist),
        label_distribution=dict(label_dist),
        imbalance_ratio=imbalance_ratio,
        warnings=warnings,
        is_valid=is_valid,
    )
    return usable, report
