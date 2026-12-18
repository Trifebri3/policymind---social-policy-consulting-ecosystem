"""Evidence-grounded policy gap analyzer respecting repository coverage limitations."""

import uuid

from app.schemas.nlp.alignment import AlignmentCandidateSchema, PolicyGapSchema
from app.services.alignment.context_resolver import ResolvedAlignmentContext
from app.services.alignment.framework_retriever import RetrievedFrameworks


def analyze_policy_gaps(
    *,
    ctx: ResolvedAlignmentContext,
    retrieved: RetrievedFrameworks,
    sdg_candidates: list[AlignmentCandidateSchema],
    policy_candidates: list[AlignmentCandidateSchema],
) -> list[PolicyGapSchema]:
    """Identify coverage, indicator, geographic, and implementation gaps without overclaiming."""
    gaps: list[PolicyGapSchema] = []
    issue_ids = [ctx.issue_id] if ctx.issue_id else []
    sdg_codes = [c.target_code for c in sdg_candidates]
    pol_ids = list({c.policy_id for c in policy_candidates if c.policy_id})

    repo_limitation = (
        "No matching item was found in the documents reviewed; "
        "repository coverage may not include all sectoral or regional regulations."
    )

    if not policy_candidates:
        gaps.append(
            PolicyGapSchema(
                gap_id=f"GAP-{uuid.uuid4().hex[:10].upper()}",
                gap_type="problem_coverage",
                description=(
                    f"No matching policy provision was found in the documents reviewed for '{ctx.issue_name}'."
                ),
                related_issue_ids=issue_ids,
                related_sdg_targets=sdg_codes,
                related_policy_ids=[],
                relevant_provision_ids=[],
                evidence_ids=[],
                assessment_status="pending_review",
                limitations=[repo_limitation],
            )
        )
        return gaps

    no_indicator_pols = [
        c.policy_id
        for c in policy_candidates
        if c.policy_id
        and c.dimensions.get("indicator_coverage")
        and c.dimensions["indicator_coverage"].value == "none"
    ]
    if no_indicator_pols:
        gaps.append(
            PolicyGapSchema(
                gap_id=f"GAP-{uuid.uuid4().hex[:10].upper()}",
                gap_type="indicator_coverage",
                description=(
                    "No matching monitoring indicator was found in the policy documents reviewed "
                    "for one or more aligned provisions."
                ),
                related_issue_ids=issue_ids,
                related_sdg_targets=sdg_codes,
                related_policy_ids=list(dict.fromkeys(no_indicator_pols)),
                relevant_provision_ids=[c.target_ref_id for c in policy_candidates if c.policy_id in no_indicator_pols],
                evidence_ids=[],
                assessment_status="pending_review",
                limitations=[repo_limitation],
            )
        )

    no_local_geo = [
        c.policy_id
        for c in policy_candidates
        if c.policy_id
        and c.dimensions.get("geographic_fit")
        and c.dimensions["geographic_fit"].value == "limited"
    ]
    if no_local_geo:
        gaps.append(
            PolicyGapSchema(
                gap_id=f"GAP-{uuid.uuid4().hex[:10].upper()}",
                gap_type="geographic_coverage",
                description=(
                    "Retrieved policy provisions belong to a different jurisdiction than the requested local scope."
                ),
                related_issue_ids=issue_ids,
                related_sdg_targets=sdg_codes,
                related_policy_ids=list(dict.fromkeys(no_local_geo)),
                relevant_provision_ids=[],
                evidence_ids=[],
                assessment_status="pending_review",
                limitations=[repo_limitation],
            )
        )

    return gaps
