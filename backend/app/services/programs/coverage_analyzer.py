"""Program coverage and gap analyzer across issue, cause, intervention, and geography."""

import uuid

from app.schemas.nlp.programs import (
    CoverageStatus,
    ProgramCoverageGapSchema,
    ProgramMatchAnalyzeRequest,
    ProgramMatchCandidateSchema,
)


def analyze_program_coverage(
    *,
    req: ProgramMatchAnalyzeRequest,
    matches: list[ProgramMatchCandidateSchema],
    cause_names: list[str],
    intervention_names: list[str],
) -> list[ProgramCoverageGapSchema]:
    """Identify covered, partially_covered, no_match_found, and insufficient_information gaps."""
    gaps: list[ProgramCoverageGapSchema] = []
    scope_note = (
        "Coverage evaluated against currently registered programs in Program Registry; "
        "'no_match_found' does not imply no real-world program exists."
    )

    # 1. Issue coverage
    issue_hits = [
        m.program_id
        for m in matches
        if m.dimensions.get("issue_relevance") and m.dimensions["issue_relevance"].result in {"high", "medium"}
    ]
    issue_status: CoverageStatus = "covered" if issue_hits else "no_match_found"
    gaps.append(
        ProgramCoverageGapSchema(
            gap_id=f"PGAP-{uuid.uuid4().hex[:10].upper()}",
            coverage_level="issue_coverage",
            target_entity=req.issue_id or "Target Issue",
            coverage_status=issue_status,
            relevant_program_ids=issue_hits,
            missing_information=[] if issue_hits else ["Verified program addressing target issue"],
            search_scope_note=scope_note,
        )
    )

    # 2. Root-cause coverage
    if cause_names:
        cause_hits = [
            m.program_id
            for m in matches
            if m.dimensions.get("root_cause_relevance") and m.dimensions["root_cause_relevance"].result in {"high", "medium"}
        ]
        c_status: CoverageStatus = (
            "covered" if len(cause_hits) >= len(cause_names) else ("partially_covered" if cause_hits else "no_match_found")
        )
        gaps.append(
            ProgramCoverageGapSchema(
                gap_id=f"PGAP-{uuid.uuid4().hex[:10].upper()}",
                coverage_level="root_cause_coverage",
                target_entity=", ".join(cause_names[:3]),
                coverage_status=c_status,
                relevant_program_ids=cause_hits,
                missing_information=[] if c_status == "covered" else ["Programs targeting remaining root causes"],
                search_scope_note=scope_note,
            )
        )

    # 3. Intervention coverage
    if intervention_names:
        int_hits = [
            m.program_id
            for m in matches
            if m.dimensions.get("intervention_compatibility")
            and m.dimensions["intervention_compatibility"].result in {"high", "medium"}
        ]
        i_status: CoverageStatus = (
            "covered" if len(int_hits) >= len(intervention_names) else ("partially_covered" if int_hits else "no_match_found")
        )
        gaps.append(
            ProgramCoverageGapSchema(
                gap_id=f"PGAP-{uuid.uuid4().hex[:10].upper()}",
                coverage_level="intervention_coverage",
                target_entity=", ".join(intervention_names[:3]),
                coverage_status=i_status,
                relevant_program_ids=int_hits,
                missing_information=[] if i_status == "covered" else ["Implementing programs for unmatched interventions"],
                search_scope_note=scope_note,
            )
        )

    # 4. Geographic coverage
    if req.location:
        geo_hits = [
            m.program_id
            for m in matches
            if m.dimensions.get("geographic_fit") and m.dimensions["geographic_fit"].result == "high"
        ]
        geo_unknown = [
            m.program_id
            for m in matches
            if m.dimensions.get("geographic_fit") and m.dimensions["geographic_fit"].result == "unknown"
        ]
        g_status: CoverageStatus = (
            "covered" if geo_hits else ("insufficient_information" if geo_unknown else "no_match_found")
        )
        gaps.append(
            ProgramCoverageGapSchema(
                gap_id=f"PGAP-{uuid.uuid4().hex[:10].upper()}",
                coverage_level="geographic_coverage",
                target_entity=req.location,
                coverage_status=g_status,
                relevant_program_ids=geo_hits or geo_unknown,
                missing_information=[] if geo_hits else [f"Confirmed program presence in {req.location}"],
                search_scope_note=scope_note,
            )
        )

    return gaps
