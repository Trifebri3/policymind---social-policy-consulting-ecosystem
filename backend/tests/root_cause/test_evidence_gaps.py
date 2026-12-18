"""Tests for evidence gap detection and gold evaluation metrics (Sprint 5A)."""

from app.schemas.nlp.root_cause import DimensionAssessmentSchema, RootCauseCandidateSchema
from app.services.root_cause.evaluation import GoldRootCauseSample, evaluate_root_cause_on_gold
from app.services.root_cause.evidence_gap_detector import detect_evidence_gaps


def test_detect_evidence_gaps_for_missing_causal_local_and_corrob():
    c = RootCauseCandidateSchema(
        candidate_id="C1",
        analysis_id="RCA-1",
        entity_id="ENT-1",
        factor_name="Faktor X",
        factor_role="unknown",
        classification_method="rule_based",
        classification_rationale="test",
        rank_order=1,
        composite_rank_score=0.2,
        ranking_profile="balanced",
        assessments={
            "causal_support": DimensionAssessmentSchema(dimension="causal_support", value="low", numeric_score=0.2, rationale="low"),
            "context_fit": DimensionAssessmentSchema(dimension="context_fit", value="unknown", numeric_score=0.5, rationale="unknown"),
            "independent_corroboration": DimensionAssessmentSchema(dimension="independent_corroboration", value="none", numeric_score=0.0, rationale="none"),
        },
        validation_status="unvalidated",
    )
    gaps = detect_evidence_gaps([c])
    gap_types = {g.gap_type for g in gaps}
    assert "missing_mechanism_evidence" in gap_types
    assert "missing_local_data" in gap_types
    assert "missing_independent_sources" in gap_types
    assert "pending_expert_validation" in gap_types


def test_evaluate_root_cause_on_gold_metrics():
    c1 = RootCauseCandidateSchema(
        candidate_id="C1",
        analysis_id="RCA-1",
        entity_id="CAU-LOG",
        factor_name="Logistik",
        factor_role="structural_driver_candidate",
        classification_method="rule_based",
        classification_rationale="test",
        supporting_relation_ids=["R1"],
        rank_order=1,
        composite_rank_score=0.8,
        ranking_profile="balanced",
    )
    sample = GoldRootCauseSample(
        issue_id="ISS-FOD-RUR",
        expected_factor_ids=["CAU-LOG"],
        factor_roles={"CAU-LOG": "structural_driver_candidate"},
        graded_relevance={"CAU-LOG": 3},
        dataset_source_type="synthetic",
    )
    metrics = evaluate_root_cause_on_gold([sample], lambda _s: [c1], k=1)
    assert metrics["precision_at_k"] == 1.0
    assert metrics["recall_at_k"] == 1.0
    assert metrics["ndcg_at_k"] == 1.0
    assert metrics["factor_classification_macro_f1"] == 1.0
    assert metrics["evidence_traceability_rate"] == 1.0
    assert metrics["evaluation_scope"] == "synthetic_pipeline_evaluation"
