"""Deterministic, configurable multi-dimensional candidate ranker with sensitivity analysis."""

from typing import Any

from app.schemas.nlp.root_cause import RootCauseCandidateSchema

RANKING_PROFILES: dict[str, dict[str, float]] = {
    "balanced": {
        "relevance": 0.15,
        "causal_support": 0.25,
        "source_quality": 0.20,
        "context_fit": 0.15,
        "temporal_fit": 0.10,
        "independent_corroboration": 0.10,
        "contradiction_level": 0.05,
    },
    "causal_evidence_first": {
        "relevance": 0.10,
        "causal_support": 0.35,
        "source_quality": 0.25,
        "context_fit": 0.10,
        "temporal_fit": 0.05,
        "independent_corroboration": 0.10,
        "contradiction_level": 0.05,
    },
    "contextual_fit_first": {
        "relevance": 0.15,
        "causal_support": 0.15,
        "source_quality": 0.15,
        "context_fit": 0.30,
        "temporal_fit": 0.15,
        "independent_corroboration": 0.05,
        "contradiction_level": 0.05,
    },
}


def compute_composite_score(
    candidate: RootCauseCandidateSchema,
    weights: dict[str, float],
) -> float:
    """Compute weighted sum over normalized [0, 1] assessment dimensions (not causal probability)."""
    total_w = sum(weights.values()) or 1.0
    score = 0.0
    for dim, w in weights.items():
        dim_obj = candidate.assessments.get(dim)
        val = dim_obj.numeric_score if dim_obj is not None else 0.0
        score += (w / total_w) * val
    return round(score, 4)


def rank_candidates(
    candidates: list[RootCauseCandidateSchema],
    profile: str = "balanced",
    custom_weights: dict[str, float] | None = None,
) -> list[RootCauseCandidateSchema]:
    """Deterministically rank candidates using the selected profile and tie-breaking."""
    weights = custom_weights or RANKING_PROFILES.get(profile, RANKING_PROFILES["balanced"])
    scored: list[RootCauseCandidateSchema] = []
    for c in candidates:
        comp = compute_composite_score(c, weights)
        scored.append(
            c.model_copy(
                update={
                    "composite_rank_score": comp,
                    "ranking_profile": profile,
                }
            )
        )

    scored.sort(key=lambda x: (-x.composite_rank_score, x.factor_name.lower(), x.entity_id))
    return [c.model_copy(update={"rank_order": idx}) for idx, c in enumerate(scored, start=1)]


def run_sensitivity_analysis(candidates: list[RootCauseCandidateSchema]) -> dict[str, Any]:
    """Compare candidate rankings across all predefined weight profiles."""
    if not candidates:
        return {"profiles": {}, "top_candidate_stable": True}
    profile_orders: dict[str, list[str]] = {}
    top_ids: set[str] = set()
    for name in RANKING_PROFILES:
        ranked = rank_candidates(candidates, profile=name)
        profile_orders[name] = [c.entity_id for c in ranked]
        if ranked:
            top_ids.add(ranked[0].entity_id)
    return {
        "profiles": profile_orders,
        "top_candidate_stable": len(top_ids) <= 1,
    }
