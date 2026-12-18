"""8-dimension alignment assessor and classification logic (Sprint 6A)."""

import uuid

from app.schemas.nlp.alignment import (
    AlignmentAnalyzeRequest,
    AlignmentClassification,
    AlignmentDimensionSchema,
)
from app.services.alignment.context_resolver import ResolvedAlignmentContext
from app.services.alignment.semantic_matcher import CandidateMatchResult

WEIGHT_PROFILES: dict[str, dict[str, float]] = {
    "balanced": {
        "relevance": 0.20,
        "target_specificity": 0.15,
        "geographic_fit": 0.15,
        "temporal_fit": 0.10,
        "population_fit": 0.10,
        "implementation_evidence": 0.10,
        "indicator_coverage": 0.10,
        "evidence_quality": 0.10,
    },
    "evidence_first": {
        "relevance": 0.15,
        "target_specificity": 0.10,
        "geographic_fit": 0.10,
        "temporal_fit": 0.05,
        "population_fit": 0.05,
        "implementation_evidence": 0.20,
        "indicator_coverage": 0.15,
        "evidence_quality": 0.20,
    },
    "context_first": {
        "relevance": 0.15,
        "target_specificity": 0.15,
        "geographic_fit": 0.25,
        "temporal_fit": 0.15,
        "population_fit": 0.15,
        "implementation_evidence": 0.05,
        "indicator_coverage": 0.05,
        "evidence_quality": 0.05,
    },
}


def assess_alignment_dimensions(
    *,
    ctx: ResolvedAlignmentContext,
    req: AlignmentAnalyzeRequest,
    match: CandidateMatchResult,
    is_sdg: bool,
    jurisdiction: str,
    legal_status: str,
    has_indicators: bool,
    has_target_populations: bool,
    source_verification_status: str,
    source_type: str,
    source_refs: list[str],
) -> tuple[AlignmentClassification, dict[str, AlignmentDimensionSchema], float]:
    """Assess 8 independent alignment dimensions and determine controlled classification."""
    # 1. Relevance
    rel_val = "high" if match.lexical_score >= 0.35 or "exact_match" in match.methods else "medium"
    rel_score = max(0.45, match.lexical_score)

    # 2. Target specificity
    spec_val = "high" if (has_target_populations or "exact_match" in match.methods) else "medium"
    spec_score = 0.8 if spec_val == "high" else 0.55

    # 3. Geographic fit
    if is_sdg:
        geo_val, geo_score = "medium", 0.6
        geo_rat = "Global UN SDG target; requires national/regional policy translation for local jurisdiction."
    else:
        j_low = jurisdiction.lower()
        if any(g.lower() in j_low for g in ctx.geographic_terms):
            geo_val, geo_score = "high", 0.9
            geo_rat = f"Policy jurisdiction '{jurisdiction}' matches requested geographic context."
        elif "indonesia" in j_low or "nasional" in j_low:
            geo_val, geo_score = "medium", 0.65
            geo_rat = f"National-level jurisdiction '{jurisdiction}' applies broadly."
        else:
            geo_val, geo_score = "limited", 0.3
            geo_rat = f"Jurisdiction '{jurisdiction}' differs from requested local context."

    # 4. Temporal fit
    if "historical" in legal_status or legal_status in {"expired", "superseded", "repealed"}:
        tmp_val, tmp_score = "limited", 0.3
        tmp_rat = f"Historical or inactive policy status ({legal_status})."
    else:
        tmp_val, tmp_score = "high", 0.8
        tmp_rat = "Active within requested analysis period."

    # 5. Population fit
    pop_val = "high" if has_target_populations else "unknown"
    pop_score = 0.8 if has_target_populations else 0.4

    # 6. Implementation evidence
    imp_val = "limited" if is_sdg else "medium"
    imp_score = 0.35 if is_sdg else 0.5
    imp_rat = "Alignment to target text alone does not establish implementation effectiveness."

    # 7. Indicator coverage
    ind_val = "high" if has_indicators else "none"
    ind_score = 0.85 if has_indicators else 0.1

    # 8. Evidence quality
    if source_type == "synthetic":
        eq_val, eq_score = "low", 0.1
        eq_rat = "Synthetic source only; cannot be used as real-world evidence."
    elif source_verification_status == "verified":
        eq_val, eq_score = "high", 0.85
        eq_rat = "Verified official source metadata."
    else:
        eq_val, eq_score = "medium", 0.55
        eq_rat = "Source document cited, pending human verification."

    dims = {
        "relevance": AlignmentDimensionSchema(
            dimension="relevance", value=rel_val, numeric_score=rel_score,
            rationale=f"Matched terms: {', '.join(match.matched_terms)}.", supporting_refs=source_refs,
        ),
        "target_specificity": AlignmentDimensionSchema(
            dimension="target_specificity", value=spec_val, numeric_score=spec_score,
            rationale="Evaluates presence of explicit target scope or population.", supporting_refs=source_refs,
        ),
        "geographic_fit": AlignmentDimensionSchema(
            dimension="geographic_fit", value=geo_val, numeric_score=geo_score,  # type: ignore[arg-type]
            rationale=geo_rat, supporting_refs=source_refs,
        ),
        "temporal_fit": AlignmentDimensionSchema(
            dimension="temporal_fit", value=tmp_val, numeric_score=tmp_score,  # type: ignore[arg-type]
            rationale=tmp_rat, supporting_refs=source_refs,
        ),
        "population_fit": AlignmentDimensionSchema(
            dimension="population_fit", value=pop_val, numeric_score=pop_score,  # type: ignore[arg-type]
            rationale="Target population explicitly stated." if has_target_populations else "Target population not specified in excerpt.",
            supporting_refs=source_refs,
        ),
        "implementation_evidence": AlignmentDimensionSchema(
            dimension="implementation_evidence", value=imp_val, numeric_score=imp_score,  # type: ignore[arg-type]
            rationale=imp_rat, supporting_refs=source_refs,
        ),
        "indicator_coverage": AlignmentDimensionSchema(
            dimension="indicator_coverage", value=ind_val, numeric_score=ind_score,  # type: ignore[arg-type]
            rationale="Official monitoring indicators linked." if has_indicators else "No monitoring indicator linked in reviewed scope.",
            supporting_refs=source_refs,
        ),
        "evidence_quality": AlignmentDimensionSchema(
            dimension="evidence_quality", value=eq_val, numeric_score=eq_score,  # type: ignore[arg-type]
            rationale=eq_rat, supporting_refs=source_refs,
        ),
    }

    # Controlled classification
    if "exact_match" in match.methods or match.lexical_score >= 0.45:
        classification: AlignmentClassification = "direct_alignment"
    elif match.lexical_score >= 0.2:
        classification = "indirect_alignment"
    else:
        classification = "potential_alignment"

    weights = WEIGHT_PROFILES.get(req.ranking_profile, WEIGHT_PROFILES["balanced"])
    comp = round(sum(weights[k] * dims[k].numeric_score for k in weights), 4)
    return classification, dims, comp
