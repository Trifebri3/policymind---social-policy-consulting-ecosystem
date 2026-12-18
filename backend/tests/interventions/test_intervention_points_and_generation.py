"""Tests for intervention point identification, structured generation, and LLM fallback (Sprint 6B)."""

from app.services.interventions.context_resolver import InterventionContext
from app.services.interventions.intervention_generator import generate_intervention_candidates
from app.services.interventions.intervention_point_identifier import identify_intervention_points


class _FailingLLM:
    def generate_candidates(self, context, points):
        raise RuntimeError("Local LLM offline")


def test_intervention_points_and_deterministic_fallback():
    ctx = InterventionContext(
        issue_id="ISS-1",
        issue_name="Rendahnya Produktivitas Pertanian",
        root_cause_candidates=[
            {
                "entity_id": "CAU-1",
                "factor_name": "Keterbatasan infrastruktur irigasi",
                "factor_role": "structural_driver_candidate",
                "validation_status": "unvalidated",
                "evidence_ids": ["EVD-1"],
            }
        ],
        sdg_target_ids=["2.3"],
        policy_ids=["POL-1"],
    )
    points = identify_intervention_points(analysis_id="AN-1", ctx=ctx)
    assert len(points) == 1
    assert points[0].category == "infrastructure_constraint"
    assert len(points[0].dimensions) == 7

    cands = generate_intervention_candidates(
        analysis_id="AN-1",
        ctx=ctx,
        points=points,
        time_horizons=["short_term", "medium_term", "long_term"],
        llm_provider=_FailingLLM(),
    )
    assert len(cands) == 3
    assert {c.time_horizon for c in cands} == {"short_term", "medium_term", "long_term"}
    assert all(c.validation_status == "unvalidated" for c in cands)
    assert all(c.resource_requirements[0].estimate_status == "not_estimated" for c in cands)


def test_skips_long_term_when_no_causal_or_policy_context():
    ctx = InterventionContext(issue_id="ISS-ONLY", issue_name="Isu Umum")
    points = identify_intervention_points(analysis_id="AN-2", ctx=ctx)
    cands = generate_intervention_candidates(
        analysis_id="AN-2",
        ctx=ctx,
        points=points,
        time_horizons=["short_term", "long_term"],
    )
    assert [c.time_horizon for c in cands] == ["short_term"]
