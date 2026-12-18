"""Transparent program comparison engine with sensitivity check."""

from app.schemas.nlp.programs import (
    ProgramCompareRequest,
    ProgramComparisonResponse,
    ProgramMatchCandidateSchema,
)
from app.services.programs.matching_engine import DEFAULT_MATCH_WEIGHTS, _RESULT_TO_NUM


def compare_matched_programs(
    *,
    req: ProgramCompareRequest,
    candidates: list[ProgramMatchCandidateSchema],
) -> ProgramComparisonResponse:
    """Compare matched programs across dimensions with optional ranking and sensitivity check."""
    weights = req.weights or DEFAULT_MATCH_WEIGHTS
    selected = [c for c in candidates if c.program_id in set(req.program_ids)]

    rows = []
    for c in selected:
        dim_summary = {k: v.result for k, v in c.dimensions.items()}
        score = None
        if req.ranked:
            known_w = sum(weights.get(k, 0.0) for k, v in c.dimensions.items() if v.result != "unknown")
            if known_w > 0:
                raw = sum(
                    weights.get(k, 0.0) * _RESULT_TO_NUM.get(v.result, 0.0)
                    for k, v in c.dimensions.items()
                    if v.result != "unknown"
                )
                score = round(raw / known_w, 4)
        rows.append(
            {
                "program_id": c.program_id,
                "program_name": c.program_name,
                "dimensions": dim_summary,
                "composite_score": score,
            }
        )

    sensitivity: dict[str, str] = {}
    if req.ranked and rows:
        rows.sort(key=lambda r: (-(r["composite_score"] or 0.0), r["program_name"].lower()))
        sensitivity["requested_weights"] = rows[0]["program_id"]
        geo_sorted = sorted(
            rows,
            key=lambda r: (
                -_RESULT_TO_NUM.get(r["dimensions"].get("geographic_fit", "unknown"), -1.0),
                r["program_name"].lower(),
            ),
        )
        sensitivity["geographic_first"] = geo_sorted[0]["program_id"]

    return ProgramComparisonResponse(
        analysis_id=req.analysis_id,
        ranked=req.ranked,
        rows=rows,
        sensitivity_top_ids=sensitivity,
    )
