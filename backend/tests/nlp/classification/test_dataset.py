"""Tests for dataset loading, validation, deduplication, and leakage-safe splitting."""

from pathlib import Path

from app.nlp.classification.dataset_builder import (
    generate_synthetic_dataset,
    load_dataset,
    save_jsonl,
    split_dataset,
)
from app.nlp.classification.dataset_validator import validate_dataset
from app.nlp.classification.label_registry import get_default_label_registry
from app.schemas.nlp.classification import ClassificationSample


def test_synthetic_dataset_generation_and_jsonl_csv_loading(tmp_path: Path):
    samples = generate_synthetic_dataset(seed=42, samples_per_group=4)
    assert len(samples) >= 64
    assert all(s.source_type == "synthetic" for s in samples)
    assert all(s.annotation_status == "unvalidated" for s in samples)

    jsonl_path = tmp_path / "sample.jsonl"
    save_jsonl(samples[:5], jsonl_path)
    loaded_jsonl = load_dataset(jsonl_path)
    assert len(loaded_jsonl) == 5
    assert loaded_jsonl[0].sample_id == samples[0].sample_id

    csv_path = tmp_path / "sample.csv"
    csv_path.write_text(
        'sample_id,text,labels,language,source_type,annotation_status\n'
        'CSV-1,"Degradasi lahan menurunkan hasil panen.",environment|food_security,id,synthetic,unvalidated\n',
        encoding="utf-8",
    )
    loaded_csv = load_dataset(csv_path)
    assert len(loaded_csv) == 1
    assert loaded_csv[0].labels == ["environment", "food_security"]


def test_dataset_validation_catches_empty_invalid_and_duplicates():
    registry = get_default_label_registry()
    raw = [
        ClassificationSample(sample_id="1", text="Valid policy text one.", labels=["environment"], language="en"),
        ClassificationSample(sample_id="2", text="   ", labels=["economy"], language="en"),
        ClassificationSample(sample_id="3", text="Valid policy text one.", labels=["environment"], language="en"),
        ClassificationSample(sample_id="4", text="Unknown label text.", labels=["mars_colonization"], language="en"),
        ClassificationSample(sample_id="5", text="Empty labels text.", labels=[], language="en"),
    ]
    usable, report = validate_dataset(raw, registry=registry, dataset_version="test-v1")
    assert len(usable) == 1
    assert report.empty_text_count == 1
    assert report.duplicate_count == 1
    assert report.invalid_label_count == 1
    assert report.empty_label_count == 1
    assert report.is_valid is False  # invalid_label_count > 0


def test_group_split_prevents_source_document_leakage():
    samples = generate_synthetic_dataset(seed=42, samples_per_group=4)
    train, val, test = split_dataset(samples, seed=42)
    assert len(train) > len(val) > 0
    assert len(test) > 0

    train_docs = {s.source_document_id for s in train}
    val_docs = {s.source_document_id for s in val}
    test_docs = {s.source_document_id for s in test}
    assert train_docs.isdisjoint(val_docs)
    assert train_docs.isdisjoint(test_docs)
    assert val_docs.isdisjoint(test_docs)
