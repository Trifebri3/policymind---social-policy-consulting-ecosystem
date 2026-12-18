"""Tests for relation extraction evaluation metrics against gold datasets."""

from app.nlp.ner import EntityExtractor
from app.nlp.relations import (
    GoldRelationLink,
    GoldRelationSample,
    RuleBasedRelationExtractor,
    attribute_evidence,
    evaluate_relations_on_gold,
    generate_candidate_pairs,
    get_default_relation_registry,
)


def test_relation_gold_evaluation_metrics():
    text = "Perubahan iklim dapat menyebabkan penurunan produktivitas."
    ner = EntityExtractor().extract(text, document_id="GOLD-REL-1", chunk_id="CH-1", language="id")
    subj = next(e for e in ner.entities if e.entity_type == "CAUSE")
    obj = next(e for e in ner.entities if e.entity_type == "IMPACT")

    sample = GoldRelationSample(
        document_id="GOLD-REL-1",
        text=text,
        language="id",
        entities=ner.entities,
        relations=[
            GoldRelationLink(
                subject_entity_id=subj.entity_id,
                predicate="MAY_CONTRIBUTE_TO",
                object_entity_id=obj.entity_id,
                modality="possible",
                negation=False,
                evidence_text=text,
            )
        ],
        dataset_source_type="synthetic",
    )

    reg = get_default_relation_registry()
    ext = RuleBasedRelationExtractor()

    def _extract(s: GoldRelationSample):
        cands = generate_candidate_pairs(s.text, s.entities, reg, chunk_id="CH-1")
        return [
            attribute_evidence(raw, s.document_id, "CH-1", s.language)
            for c in cands
            for raw in ext.extract_for_candidate(s.text, c, language=s.language)
        ]

    report = evaluate_relations_on_gold([sample], _extract)
    assert report["relation_precision"] == 1.0
    assert report["relation_recall"] == 1.0
    assert report["relation_f1"] == 1.0
    assert report["exact_entity_pair_match"] == 1.0
    assert report["modality_detection_accuracy"] == 1.0
    assert report["negation_detection_accuracy"] == 1.0
    assert report["evidence_attribution_accuracy"] == 1.0
    assert report["evaluation_scope"] == "synthetic_pipeline_evaluation"
