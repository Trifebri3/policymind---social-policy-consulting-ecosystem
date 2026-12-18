"""Hybrid Program Matching Engine with 10 compatibility dimensions and unknown-preserving scoring."""

import re
import uuid

from app.db.models import ProgramRecord
from app.schemas.nlp.programs import (
    ProgramMatchAnalyzeRequest,
    ProgramMatchCandidateSchema,
    ProgramMatchDimensionSchema,
)
from app.services.alignment.semantic_matcher import match_candidate_text

PROGRAM_MATCH_ALGORITHM_VERSION = "prog-match-7a-v1.0"

DEFAULT_MATCH_WEIGHTS: dict[str, float] = {
    "issue_relevance": 0.15,
    "root_cause_relevance": 0.15,
    "intervention_compatibility": 0.15,
    "geographic_fit": 0.15,
    "population_fit": 0.10,
    "temporal_fit": 0.05,
    "sdg_alignment": 0.05,
    "policy_alignment": 0.05,
    "capacity_fit": 0.05,
    "evidence_quality": 0.10,
}

_RESULT_TO_NUM = {"high": 1.0, "medium": 0.6, "low": 0.25, "none": 0.0}


def _dim(
    name: str,
    *,
    status: str,
    result: str,
    rationale: str,
    evidence_refs: list[str] | None = None,
    missing: list[str] | None = None,
    method: str = "rule_based",
) -> ProgramMatchDimensionSchema:
    return ProgramMatchDimensionSchema(
        dimension=name,
        status=status,  # type: ignore[arg-type]
        result=result,  # type: ignore[arg-type]
        rationale=rationale,
        evidence_refs=evidence_refs or [],
        missing_information=missing or [],
        assessment_method=method,
    )


def evaluate_program_match(
    *,
    analysis_id: str,
    program: ProgramRecord,
    req: ProgramMatchAnalyzeRequest,
    issue_terms: list[str],
    cause_ids: list[str],
    cause_terms: list[str],
    intervention_ids: list[str],
    intervention_terms: list[str],
) -> ProgramMatchCandidateSchema | None:
    """Evaluate compatibility of a single program across 10 dimensions."""
    if not req.include_inactive_programs and program.program_status in {"cancelled", "archived", "suspended", "completed"}:
        return None

    methods: list[str] = []
    prog_blob = " ".join(
        [program.name, program.description]
        + list(program.objectives_json)
        + list(program.activities_json)
        + list(program.domains_json)
    )

    # 1. Issue relevance
    if req.issue_id and req.issue_id in program.issue_ids_json:
        methods.append("exact_issue_id")
        d_issue = _dim("issue_relevance", status="assessed", result="high", rationale="Exact issue_id reference in program record.", method="exact_match")
    else:
        m_issue = match_candidate_text(query_terms=issue_terms, candidate_code=program.program_code or "", candidate_text=prog_blob)
        if m_issue.matched:
            methods.extend(m_issue.methods)
            res = "high" if m_issue.lexical_score >= 0.4 else "medium"
            d_issue = _dim("issue_relevance", status="assessed", result=res, rationale=f"Matched terms: {', '.join(m_issue.matched_terms)}.", method="lexical_match")
        else:
            d_issue = _dim("issue_relevance", status="assessed", result="none", rationale="No issue match found in program text or links.")

    # 2. Root cause relevance
    if set(cause_ids) & set(program.cause_ids_json):
        methods.append("exact_cause_id")
        d_cause = _dim("root_cause_relevance", status="assessed", result="high", rationale="Program explicitly targets linked root-cause ID.", method="exact_match")
    elif cause_terms:
        m_c = match_candidate_text(query_terms=cause_terms, candidate_code="", candidate_text=prog_blob)
        if m_c.matched:
            methods.append("lexical_cause_match")
            d_cause = _dim("root_cause_relevance", status="assessed", result="medium", rationale=f"Program addresses cause terms: {', '.join(m_c.matched_terms)}.", method="lexical_match")
        else:
            d_cause = _dim("root_cause_relevance", status="assessed", result="none", rationale="No root-cause overlap detected.")
    else:
        d_cause = _dim("root_cause_relevance", status="unknown", result="unknown", rationale="No root-cause context provided.", missing=["root_cause_analysis_id"])

    # 3. Intervention compatibility
    if set(intervention_ids) & set(program.intervention_ids_json):
        methods.append("exact_intervention_id")
        d_int = _dim("intervention_compatibility", status="assessed", result="high", rationale="Exact intervention_id link recorded.", method="exact_match")
    elif intervention_terms:
        m_i = match_candidate_text(query_terms=intervention_terms, candidate_code="", candidate_text=" ".join(program.activities_json) + " " + program.description)
        if m_i.matched:
            methods.append("activity_compatibility")
            d_int = _dim("intervention_compatibility", status="assessed", result="medium", rationale=f"Program activities align with terms: {', '.join(m_i.matched_terms)}.", method="rule_based")
        else:
            d_int = _dim("intervention_compatibility", status="assessed", result="low", rationale="Program activities do not clearly match requested intervention activities.")
    else:
        d_int = _dim("intervention_compatibility", status="unknown", result="unknown", rationale="No intervention requirements supplied.", missing=["intervention_analysis_id"])

    # Must have at least one positive match signal on issue, cause, or intervention
    if d_issue.result == "none" and d_cause.result in {"none", "unknown"} and d_int.result in {"none", "low", "unknown"}:
        return None

    # 4. Geographic fit
    if not req.location or not program.locations_json:
        d_geo = _dim("geographic_fit", status="missing_data", result="unknown", rationale="Location filter or program location metadata missing.", missing=["location"])
    elif any(req.location.lower() in loc.lower() or loc.lower() in req.location.lower() for loc in program.locations_json):
        methods.append("geographic_match")
        d_geo = _dim("geographic_fit", status="assessed", result="high", rationale=f"Program covers '{req.location}'.")
    else:
        d_geo = _dim("geographic_fit", status="assessed", result="low", rationale=f"Program locations ({', '.join(program.locations_json)}) differ from '{req.location}'.")

    # 5. Population fit
    if not req.target_population or not program.target_population_json:
        d_pop = _dim("population_fit", status="missing_data", result="unknown", rationale="Target population metadata incomplete.", missing=["target_population"])
    elif any(
        p.lower() in tp.lower() or tp.lower() in p.lower()
        for p in req.target_population
        for tp in program.target_population_json
    ):
        d_pop = _dim("population_fit", status="assessed", result="high", rationale="Target population matches requested group.")
    else:
        d_pop = _dim("population_fit", status="assessed", result="low", rationale="Target population differs from requested group.")

    # 6. Temporal fit
    if not program.start_date and not program.end_date:
        d_tmp = _dim("temporal_fit", status="missing_data", result="unknown", rationale="Program start/end dates not recorded.", missing=["start_date", "end_date"])
    elif program.program_status == "active":
        d_tmp = _dim("temporal_fit", status="assessed", result="high", rationale=f"Program is active ({program.start_date or '?'}..{program.end_date or '?'}).")
    else:
        d_tmp = _dim("temporal_fit", status="assessed", result="medium", rationale=f"Program lifecycle status is '{program.program_status}'.")

    # 7. SDG alignment
    d_sdg = (
        _dim("sdg_alignment", status="assessed", result="high", rationale=f"Linked to SDG targets: {', '.join(program.sdg_target_ids_json)}.")
        if program.sdg_target_ids_json
        else _dim("sdg_alignment", status="missing_data", result="unknown", rationale="No SDG targets linked.", missing=["sdg_target_ids"])
    )

    # 8. Policy alignment
    d_pol = (
        _dim("policy_alignment", status="assessed", result="high", rationale=f"Linked to policies: {', '.join(program.policy_ids_json)}.")
        if program.policy_ids_json
        else _dim("policy_alignment", status="missing_data", result="unknown", rationale="No policy links recorded.", missing=["policy_ids"])
    )

    # 9. Capacity fit
    d_cap = (
        _dim("capacity_fit", status="assessed", result="medium", rationale=f"Declared capacity: {program.capacity} beneficiaries.")
        if program.capacity is not None
        else _dim("capacity_fit", status="missing_data", result="unknown", rationale="Program capacity not specified.", missing=["capacity"])
    )

    # 10. Evidence quality
    if program.source_type == "synthetic":
        d_ev = _dim("evidence_quality", status="assessed", result="low", rationale="Synthetic test record only.", evidence_refs=list(program.evidence_ids_json))
    elif program.validation_status == "verified" and program.evidence_ids_json:
        d_ev = _dim("evidence_quality", status="assessed", result="high", rationale="Verified program with cited evidence.", evidence_refs=list(program.evidence_ids_json))
    elif program.evidence_ids_json:
        d_ev = _dim("evidence_quality", status="assessed", result="medium", rationale="Evidence cited; program pending verification.", evidence_refs=list(program.evidence_ids_json))
    else:
        d_ev = _dim("evidence_quality", status="missing_data", result="unknown", rationale="No supporting evidence IDs recorded.", missing=["evidence_ids"])

    dims = {
        "issue_relevance": d_issue,
        "root_cause_relevance": d_cause,
        "intervention_compatibility": d_int,
        "geographic_fit": d_geo,
        "population_fit": d_pop,
        "temporal_fit": d_tmp,
        "sdg_alignment": d_sdg,
        "policy_alignment": d_pol,
        "capacity_fit": d_cap,
        "evidence_quality": d_ev,
    }

    # Weighted score over KNOWN (assessed) dimensions only — unknown values are NOT silently treated as 0 or 1
    weights = req.weights or DEFAULT_MATCH_WEIGHTS
    known_weight_sum = sum(weights.get(k, 0.0) for k, v in dims.items() if v.result != "unknown")
    comp_score: float | None = None
    if known_weight_sum > 0:
        raw_sum = sum(
            weights.get(k, 0.0) * _RESULT_TO_NUM.get(v.result, 0.0)
            for k, v in dims.items()
            if v.result != "unknown"
        )
        comp_score = round(raw_sum / known_weight_sum, 4)

    return ProgramMatchCandidateSchema(
        candidate_id=f"PMC-{uuid.uuid4().hex[:10].upper()}",
        analysis_id=analysis_id,
        program_id=program.program_id,
        program_name=program.name,
        matching_methods=list(dict.fromkeys(methods)),
        dimensions=dims,
        explanation=(
            f"Matched via {', '.join(dict.fromkeys(methods))}. "
            f"Unknown/missing dimensions preserved as 'unknown' without imputation."
        ),
        composite_score=comp_score,
        assessment_status="requires_review",
        validation_status="unvalidated",
        review_status="pending",
    )
