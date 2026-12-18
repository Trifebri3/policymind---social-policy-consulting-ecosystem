"""Transparent 9-dimension Intervention Comparison Engine with optional sensitivity analysis."""

import uuid

from app.schemas.nlp.interventions import (
    ComparisonRowSchema,
    InterventionCandidateSchema,
    InterventionComparisonResponse,
)

DEFAULT_COMPARISON_WEIGHTS: dict[str, float] = {
    "relevance": 0.15,
    "evidence_strength": 0.15,
    "feasibility": 0.15,
    "financial_information_completeness": 0.10,
    "equity": 0.10,
    "environmental_impact": 0.10,
    "implementation_readiness": 0.10,
    "risk": 0.05,
    "strategic_alignment": 0.10,
}

_RATING_TO_NUM = {
    "high": 0.9,
    "moderate": 0.65,
    "medium": 0.65,
    "low": 0.3,
    "limited": 0.35,
    "not_assessed": 0.0,
    "insufficient_information": 0.0,
    "unknown": 0.0,
}


def compare_interventions(
    *,
    analysis_id: str,
    candidates: list[InterventionCandidateSchema],
    weights: dict[str, float] | None = None,
    ranked: bool = False,
) -> InterventionComparisonResponse:
    """Compare intervention candidates across 9 dimensions without automatically declaring a winner."""
    used_weights = weights or dict(DEFAULT_COMPARISON_WEIGHTS)
    rows: list[ComparisonRowSchema] = []

    for c in candidates:
        fa_by_dim = {f.dimension: f for f in c.feasibility_assessments}
        tech = fa_by_dim.get("technical")
        fin = fa_by_dim.get("financial")
        env = fa_by_dim.get("environmental")
        inst = fa_by_dim.get("institutional")

        dim_labels: dict[str, str] = {
            "relevance": "high" if c.target_cause_ids else "medium",
            "evidence_strength": "medium" if c.evidence_ids else "insufficient_information",
            "feasibility": tech.status if tech else "not_assessed",
            "financial_information_completeness": (
                "moderate" if (fin and fin.status != "insufficient_information") else "insufficient_information"
            ),
            "equity": "medium" if c.target_population else "not_assessed",
            "environmental_impact": env.status if env else "not_assessed",
            "implementation_readiness": inst.status if inst else "not_assessed",
            "risk": "assessed" if c.risks else "not_assessed",
            "strategic_alignment": "high" if (c.related_sdg_target_ids or c.related_policy_ids) else "limited",
        }
        missing = [k for k, v in dim_labels.items() if v in {"not_assessed", "insufficient_information"}]

        comp_score: float | None = None
        if ranked:
            total_w = sum(used_weights.values()) or 1.0
            s = 0.0
            for k, w in used_weights.items():
                val = dim_labels.get(k, "not_assessed")
                num = 0.6 if val == "assessed" else _RATING_TO_NUM.get(val, 0.0)
                s += (w / total_w) * num
            comp_score = round(s, 4)

        rows.append(
            ComparisonRowSchema(
                intervention_id=c.intervention_id,
                name=c.name,
                time_horizon=c.time_horizon,
                dimensions=dim_labels,
                missing_dimensions=missing,
                composite_score=comp_score,
                rank=None,
            )
        )

    sensitivity: dict[str, str] = {}
    if ranked and rows:
        rows.sort(key=lambda r: (-(r.composite_score or 0.0), r.name.lower(), r.intervention_id))
        rows = [r.model_copy(update={"rank": idx}) for idx, r in enumerate(rows, start=1)]
        sensitivity["requested_weights"] = rows[0].intervention_id
        # Evidence-heavy sensitivity check
        ev_rows = sorted(
            rows,
            key=lambda r: (
                -_RATING_TO_NUM.get(r.dimensions.get("evidence_strength", "not_assessed"), 0.0),
                r.name.lower(),
            ),
        )
        sensitivity["evidence_first"] = ev_rows[0].intervention_id

    return InterventionComparisonResponse(
        comparison_id=f"CMP-{uuid.uuid4().hex[:10].upper()}",
        analysis_id=analysis_id,
        ranked=ranked,
        weights_used=used_weights,
        rows=rows,
        sensitivity_top_ids=sensitivity,
    )
