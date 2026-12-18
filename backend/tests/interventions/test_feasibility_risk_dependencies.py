"""Tests for 6-dimension feasibility, risk provenance, and circular dependency detection (Sprint 6B)."""

from app.schemas.nlp.interventions import (
    DependencySchema,
    FeasibilityAssessRequest,
    InterventionCandidateSchema,
)
from app.services.interventions.dependency_mapper import validate_dependency_graph
from app.services.interventions.feasibility_assessor import assess_intervention_feasibility
from app.services.interventions.risk_analyzer import analyze_intervention_risks


def _cand(cid: str) -> InterventionCandidateSchema:
    return InterventionCandidateSchema(
        intervention_id=cid,
        analysis_id="AN-1",
        name=f"Cand {cid}",
        description="desc",
        intervention_type="capacity",
        time_horizon="short_term",
        algorithm_version="int-design-6b-v1.0",
    )


def test_feasibility_all_six_dimensions_without_fabricating_costs():
    c = _cand("INT-1")
    fa = assess_intervention_feasibility(c, FeasibilityAssessRequest())
    assert len(fa) == 6
    fin = next(f for f in fa if f.dimension == "financial")
    assert fin.status == "insufficient_information"
    assert fin.rating is None  # Missing info is NOT converted to 'low'


def test_risk_analysis_preserves_unknown_likelihood_and_origin():
    c = _cand("INT-1")
    risks = analyze_intervention_risks(c)
    assert len(risks) >= 5
    assert all(r.likelihood_assessment == "unknown" for r in risks)
    assert all(r.risk_origin == "ai_generated_candidate" for r in risks)


def test_dependency_mapper_detects_circular_dependencies_and_missing_ids():
    c1, c2 = _cand("INT-1"), _cand("INT-2")
    deps = [
        DependencySchema(
            dependency_id="D1",
            analysis_id="AN-1",
            source_intervention_id="INT-1",
            target_intervention_id="INT-2",
            dependency_type="requires",
        ),
        DependencySchema(
            dependency_id="D2",
            analysis_id="AN-1",
            source_intervention_id="INT-2",
            target_intervention_id="INT-1",
            dependency_type="requires",
        ),
        DependencySchema(
            dependency_id="D3",
            analysis_id="AN-1",
            source_intervention_id="INT-1",
            target_intervention_id="INT-MISSING",
            dependency_type="enables",
        ),
    ]
    res = validate_dependency_graph(candidates=[c1, c2], dependencies=deps)
    assert len(res.circular_cycles) >= 1
    assert any("missing intervention ID" in w for w in res.warnings)
    assert any("circular dependency" in w for w in res.warnings)
