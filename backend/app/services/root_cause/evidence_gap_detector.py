"""Evidence gap detector identifying missing local, temporal, causal, and expert evidence."""

import uuid

from app.schemas.nlp.root_cause import EvidenceGapSchema, RootCauseCandidateSchema


def detect_evidence_gaps(candidates: list[RootCauseCandidateSchema]) -> list[EvidenceGapSchema]:
    """Identify evidence and validation gaps across candidate factors without inventing sources."""
    gaps: list[EvidenceGapSchema] = []
    if not candidates:
        return gaps

    missing_causal = [
        c.candidate_id for c in candidates
        if c.assessments.get("causal_support") and c.assessments["causal_support"].value in {"low", "limited", "none"}
    ]
    if missing_causal:
        gaps.append(
            EvidenceGapSchema(
                gap_id=f"GAP-{uuid.uuid4().hex[:8].upper()}",
                gap_type="missing_mechanism_evidence",
                description="One or more candidate factors lack empirical or mechanism-level causal evidence.",
                affected_candidate_ids=missing_causal,
                why_it_matters="Associations or unsubstantiated links cannot be used as causal root causes.",
                suggested_information_needed="Empirical studies or field evaluations documenting causal mechanisms.",
            )
        )

    missing_local = [
        c.candidate_id for c in candidates
        if c.assessments.get("context_fit") and c.assessments["context_fit"].value in {"limited", "unknown", "none"}
    ]
    if missing_local:
        gaps.append(
            EvidenceGapSchema(
                gap_id=f"GAP-{uuid.uuid4().hex[:8].upper()}",
                gap_type="missing_local_data",
                description="Local geographic context data is missing or mismatched for candidate factors.",
                affected_candidate_ids=missing_local,
                why_it_matters="Policy drivers vary significantly across districts and local populations.",
                suggested_information_needed="District-level reports, local survey data, or regional statistics.",
            )
        )

    missing_corrob = [
        c.candidate_id for c in candidates
        if c.assessments.get("independent_corroboration")
        and c.assessments["independent_corroboration"].value in {"none", "limited"}
    ]
    if missing_corrob:
        gaps.append(
            EvidenceGapSchema(
                gap_id=f"GAP-{uuid.uuid4().hex[:8].upper()}",
                gap_type="missing_independent_sources",
                description="Candidates rely on zero or a single source document without independent corroboration.",
                affected_candidate_ids=missing_corrob,
                why_it_matters="Single-source claims carry higher risk of bias or local reporting artifacts.",
                suggested_information_needed="At least two independent research or institutional sources.",
            )
        )

    unvalidated = [c.candidate_id for c in candidates if c.validation_status == "unvalidated"]
    if unvalidated:
        gaps.append(
            EvidenceGapSchema(
                gap_id=f"GAP-{uuid.uuid4().hex[:8].upper()}",
                gap_type="pending_expert_validation",
                description="Candidate factors have not yet been reviewed and validated by domain experts.",
                affected_candidate_ids=unvalidated,
                why_it_matters="Unreviewed NLP/graph candidates must not be treated as verified conclusions.",
                suggested_information_needed="Domain expert review via PATCH /api/v1/root-cause/candidates/{id}/review.",
            )
        )

    return gaps
