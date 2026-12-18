"""Tests for Theory of Change, MEL indicators, and 9-dimension comparison (Sprint 6B)."""

from app.schemas.nlp.interventions import (
    InterventionCandidateSchema,
    MonitoringIndicatorCreateRequest,
)
from app.services.interventions.comparison_engine import compare_interventions
from app.services.interventions.indicator_designer import create_monitoring_indicator
from app.services.interventions.theory_of_change_builder import build_theory_of_change


def _cand(cid: str, name: str, ev: list[str]) -> InterventionCandidateSchema:
    return InterventionCandidateSchema(
        intervention_id=cid,
        analysis_id="AN-1",
        name=name,
        description="desc",
        intervention_type="capacity",
        time_horizon="medium_term",
        evidence_ids=ev,
        algorithm_version="int-design-6b-v1.0",
    )


def test_toc_separates_levels_and_preserves_assumptions():
    c = _cand("INT-1", "Soil Program", ["EVD-1"])
    toc = build_theory_of_change(c)
    assert len(toc.inputs) == 1
    assert len(toc.activities) == 1
    assert len(toc.outputs) == 1
    assert len(toc.outcomes) == 1
    assert len(toc.impacts) == 1
    assert len(toc.causal_links) == 4
    assert len(toc.assumptions) >= 2


def test_mel_indicator_marks_missing_baseline_and_target():
    ind = create_monitoring_indicator(
        "INT-1",
        MonitoringIndicatorCreateRequest(
            name="Farmer adoption rate",
            definition="Share of trained farmers adopting soil practices",
            indicator_level="outcome",
            calculation_formula="(adopters / trained) * 100",
            unit="percentage",
        ),
    )
    assert ind.baseline_status == "baseline_required"
    assert ind.target_status == "target_not_defined"
    assert ind.data_source == "measurement_plan_required"


def test_comparison_engine_non_ranked_and_ranked_sensitivity():
    c1 = _cand("INT-1", "Alpha", ["EVD-1"])
    c2 = _cand("INT-2", "Beta", [])

    unranked = compare_interventions(analysis_id="AN-1", candidates=[c1, c2], ranked=False)
    assert unranked.ranked is False
    assert unranked.rows[0].rank is None
    assert len(unranked.rows[0].dimensions) == 9

    ranked = compare_interventions(analysis_id="AN-1", candidates=[c1, c2], ranked=True)
    assert ranked.ranked is True
    assert ranked.rows[0].intervention_id == "INT-1"
    assert ranked.rows[0].rank == 1
    assert "not a probability of success" in ranked.score_note.lower()
