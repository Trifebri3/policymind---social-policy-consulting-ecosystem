"""Tests for deterministic candidate ranking and sensitivity analysis (Sprint 5A)."""

from app.schemas.nlp.root_cause import DimensionAssessmentSchema, RootCauseCandidateSchema
from app.services.root_cause.candidate_ranker import rank_candidates, run_sensitivity_analysis


def _make_candidate(cid: str, name: str, causal_score: float, context_score: float) -> RootCauseCandidateSchema:
    return RootCauseCandidateSchema(
        candidate_id=cid,
        analysis_id="RCA-1",
        entity_id=f"ENT-{cid}",
        factor_name=name,
        factor_role="intermediate_factor",
        classification_method="rule_based",
        classification_rationale="test",
        rank_order=0,
        composite_rank_score=0.0,
        ranking_profile="balanced",
        assessments={
            "relevance": DimensionAssessmentSchema(dimension="relevance", value="high", numeric_score=0.8, rationale="r"),
            "causal_support": DimensionAssessmentSchema(dimension="causal_support", value="medium", numeric_score=causal_score, rationale="cs"),
            "source_quality": DimensionAssessmentSchema(dimension="source_quality", value="medium", numeric_score=0.6, rationale="sq"),
            "context_fit": DimensionAssessmentSchema(dimension="context_fit", value="medium", numeric_score=context_score, rationale="cf"),
        },
    )


def test_deterministic_ranking_and_tie_handling():
    c1 = _make_candidate("C1", "Alpha", causal_score=0.9, context_score=0.3)
    c2 = _make_candidate("C2", "Beta", causal_score=0.5, context_score=0.9)
    c3 = _make_candidate("C3", "Gamma", causal_score=0.5, context_score=0.9)

    ranked = rank_candidates([c3, c2, c1], profile="causal_evidence_first")
    assert ranked[0].candidate_id == "C1"
    assert ranked[0].rank_order == 1
    assert ranked[1].factor_name == "Beta"  # deterministic tie-break by factor_name
    assert ranked[2].factor_name == "Gamma"
    assert "not causal probability" in ranked[0].score_note.lower()


def test_custom_weights_and_sensitivity_analysis():
    c1 = _make_candidate("C1", "Causal Strong", causal_score=0.95, context_score=0.2)
    c2 = _make_candidate("C2", "Context Strong", causal_score=0.2, context_score=0.95)

    custom = rank_candidates([c1, c2], custom_weights={"context_fit": 1.0})
    assert custom[0].candidate_id == "C2"

    sens = run_sensitivity_analysis([c1, c2])
    assert set(sens["profiles"].keys()) == {"balanced", "causal_evidence_first", "contextual_fit_first"}
    assert sens["profiles"]["causal_evidence_first"][0] == "ENT-C1"
    assert sens["profiles"]["contextual_fit_first"][0] == "ENT-C2"
    assert sens["top_candidate_stable"] is False
