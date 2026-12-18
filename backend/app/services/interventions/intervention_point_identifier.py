"""Strategic intervention point identifier with 7 independent evaluation dimensions."""

import re
import uuid

from app.schemas.nlp.interventions import InterventionPointSchema
from app.services.interventions.context_resolver import InterventionContext

_INFRA_RE = re.compile(r"\b(?:infrastruktur|logistik|jalan|irigasi|infrastructure|logistics)\b", re.IGNORECASE)
_INST_RE = re.compile(r"\b(?:kelembagaan|koordinasi|regulasi|kebijakan|governance|institutional)\b", re.IGNORECASE)
_RES_RE = re.compile(r"\b(?:air|tanah|lahan|biaya|modal|pendapatan|water|soil|cost|income)\b", re.IGNORECASE)


def _categorize_point(name: str) -> str:
    if _INFRA_RE.search(name):
        return "infrastructure_constraint"
    if _INST_RE.search(name):
        return "institutional_mechanism"
    if _RES_RE.search(name):
        return "resource_constraint"
    return "structural_driver"


def identify_intervention_points(
    *,
    analysis_id: str,
    ctx: InterventionContext,
) -> list[InterventionPointSchema]:
    """Identify strategic intervention points from Sprint 5A causes, 5B variables/loops, and 6A policies."""
    points: list[InterventionPointSchema] = []
    issue_ids = [ctx.issue_id] if ctx.issue_id else []

    if ctx.root_cause_candidates:
        for rc in ctx.root_cause_candidates[:8]:
            name = rc["factor_name"]
            ev = rc.get("evidence_ids", [])
            has_loops = bool(ctx.feedback_loops)
            has_pol = bool(ctx.policy_ids)

            dims = {
                "causal_relevance": {
                    "value": "high" if rc.get("factor_role") in {"validated_causal_factor", "structural_driver_candidate"} else "medium",
                    "rationale": f"Role classified as {rc.get('factor_role', 'unknown')} in Root Cause Analysis.",
                },
                "system_leverage": {
                    "value": "medium" if has_loops else "unknown",
                    "rationale": "Linked to System Thinking feedback loop(s)." if has_loops else "No feedback loop context supplied.",
                },
                "evidence_support": {
                    "value": "medium" if ev else "none",
                    "rationale": f"Backed by {len(ev)} evidence reference(s)." if ev else "No supporting evidence linked.",
                },
                "institutional_influence": {
                    "value": "unknown",
                    "rationale": "Institutional mandate requires local authority verification.",
                },
                "feasibility": {
                    "value": "not_assessed",
                    "rationale": "Pending dedicated 6-dimension feasibility assessment.",
                },
                "equity_relevance": {
                    "value": "unknown",
                    "rationale": "Distributional impact on vulnerable groups requires local assessment.",
                },
                "policy_relevance": {
                    "value": "high" if has_pol else "unknown",
                    "rationale": f"Connected to {len(ctx.policy_ids)} aligned policy document(s)." if has_pol else "No aligned policies supplied.",
                },
            }

            points.append(
                InterventionPointSchema(
                    intervention_point_id=f"IPT-{uuid.uuid4().hex[:10].upper()}",
                    analysis_id=analysis_id,
                    name=f"Intervention Point: {name}",
                    category=_categorize_point(name),
                    description=f"Candidate entry point addressing '{name}' for '{ctx.issue_name}'.",
                    related_issue_ids=issue_ids,
                    related_cause_ids=[rc["entity_id"]],
                    related_variable_ids=[v["variable_id"] for v in ctx.system_variables[:3]],
                    related_relationship_ids=[r["relationship_id"] for r in ctx.system_relationships[:3]],
                    related_loop_ids=[lp["loop_id"] for lp in ctx.feedback_loops[:2]],
                    supporting_evidence_ids=ev,
                    policy_alignment_ids=ctx.policy_ids,
                    dimensions=dims,
                    assumptions=[
                        "Addressing this point is hypothesized to influence the target issue; empirical effectiveness is unverified."
                    ],
                    uncertainty="Requires feasibility and stakeholder validation before implementation.",
                    extraction_method="upstream_synthesis",
                    validation_status="unvalidated",
                )
            )
    elif ctx.issue_id:
        points.append(
            InterventionPointSchema(
                intervention_point_id=f"IPT-{uuid.uuid4().hex[:10].upper()}",
                analysis_id=analysis_id,
                name=f"Primary Entry Point: {ctx.issue_name}",
                category="policy_implementation_mechanism",
                description=f"Baseline intervention entry point for '{ctx.issue_name}' without upstream RCA decomposition.",
                related_issue_ids=issue_ids,
                related_cause_ids=[],
                related_variable_ids=[v["variable_id"] for v in ctx.system_variables[:3]],
                related_relationship_ids=[],
                related_loop_ids=[lp["loop_id"] for lp in ctx.feedback_loops[:2]],
                supporting_evidence_ids=ctx.evidence_ids,
                policy_alignment_ids=ctx.policy_ids,
                dimensions={
                    "causal_relevance": {"value": "unknown", "rationale": "No Root Cause Analysis supplied."},
                    "evidence_support": {"value": "none", "rationale": "No upstream evidence references linked."},
                },
                assumptions=["Baseline point created from issue context alone."],
                uncertainty="Run Sprint 5A Root Cause Analysis to decompose specific causal drivers.",
                extraction_method="issue_fallback",
                validation_status="unvalidated",
            )
        )

    return points
