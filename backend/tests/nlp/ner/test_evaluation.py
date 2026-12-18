"""Tests for NER evaluation metrics against gold-annotated spans."""

from app.nlp.ner import (
    EntityExtractor,
    GoldDocumentSample,
    GoldEntitySpan,
    evaluate_ner_on_gold,
    evaluate_resolution_precision,
)


def test_ner_gold_evaluation_and_resolution_precision():
    text = "Pemkab Bandung mendukung SDG 2 pada 2026."
    gold = [
        GoldDocumentSample(
            document_id="GOLD-1",
            text=text,
            language="id",
            entities=[
                GoldEntitySpan("Pemkab Bandung", "GOVERNMENT", 0, 14, "Pemerintah Kabupaten Bandung"),
                GoldEntitySpan("SDG 2", "SDG", 25, 30, "SDG 2"),
                GoldEntitySpan("2026", "TIME_PERIOD", 36, 40, "2026"),
            ],
            dataset_source_type="synthetic",
        )
    ]
    report = evaluate_ner_on_gold(gold, EntityExtractor())
    assert report["entity_precision"] == 1.0
    assert report["entity_recall"] == 1.0
    assert report["entity_f1"] == 1.0
    assert report["exact_span_match_rate"] == 1.0
    assert report["normalization_accuracy"] == 1.0
    assert "id" in report["by_language"]
    assert report["evaluation_scope"] == "synthetic_pipeline_evaluation"

    res_prec = evaluate_resolution_precision(
        predicted_links=[("E1", "E2"), ("E3", "E4")],
        gold_equivalent_pairs={("E2", "E1")},
    )
    assert res_prec == 0.5
