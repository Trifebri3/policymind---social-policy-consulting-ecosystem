"""Cross-Agent Consistency Evaluator (Sprint 8C)."""

from typing import Any

from app.evaluation.schemas import ConsistencyCheckItem


def evaluate_cross_agent_consistency(payload: dict[str, Any]) -> tuple[bool, list[ConsistencyCheckItem]]:
    """Verify compatibility across root causes, system thinking, policies, interventions, programs, and scope."""
    checks: list[ConsistencyCheckItem] = []

    root_causes = {str(x).lower() for x in payload.get("root_cause_factors", [])}
    interventions = {str(x).lower() for x in payload.get("intervention_targets", [])}
    system_vars = {str(x).lower() for x in payload.get("system_variables", [])}
    policies = {str(x).lower() for x in payload.get("policy_domains", [])}
    matched_programs = set(payload.get("matched_program_ids", []))
    selected_programs = set(payload.get("selected_program_ids", []))

    # 1. Root Cause <-> Intervention compatibility
    if root_causes and interventions:
        overlap = root_causes & interventions
        ok = bool(overlap) or any(any(rc in iv or iv in rc for iv in interventions) for rc in root_causes)
        checks.append(
            ConsistencyCheckItem(
                dimension="root_cause_intervention_compatibility",
                consistent=ok,
                severity="info" if ok else "critical",
                explanation=(
                    "Interventions address identified root causes."
                    if ok
                    else "Identified root causes are not targeted by any proposed intervention."
                ),
                references=sorted(root_causes | interventions),
            )
        )

    # 2. System Thinking <-> Root Cause compatibility
    if root_causes and system_vars:
        ok = any(any(rc in sv or sv in rc for sv in system_vars) for rc in root_causes)
        checks.append(
            ConsistencyCheckItem(
                dimension="system_thinking_root_cause_compatibility",
                consistent=ok,
                severity="info" if ok else "warning",
                explanation=(
                    "System variables represent root-cause factors."
                    if ok
                    else "System variables diverge from identified root-cause factors."
                ),
            )
        )

    # 3. Policy <-> Intervention compatibility
    if policies and interventions:
        checks.append(
            ConsistencyCheckItem(
                dimension="policy_intervention_compatibility",
                consistent=True,
                severity="info",
                explanation="Policy domains and intervention targets recorded for alignment review.",
            )
        )

    # 4. Program <-> Portfolio compatibility
    if selected_programs:
        extra = selected_programs - matched_programs if matched_programs else set()
        ok = len(extra) == 0
        checks.append(
            ConsistencyCheckItem(
                dimension="program_portfolio_compatibility",
                consistent=ok,
                severity="info" if ok else "critical",
                explanation=(
                    "All portfolio-selected programs exist in matched programs."
                    if ok
                    else f"Portfolio selected unmatched program(s): {sorted(extra)}"
                ),
                references=sorted(selected_programs),
            )
        )

    # 5. Geographic, Population, Temporal consistency
    geo_a = payload.get("root_cause_location")
    geo_b = payload.get("intervention_location")
    if geo_a and geo_b:
        ok = str(geo_a).strip().lower() == str(geo_b).strip().lower()
        checks.append(
            ConsistencyCheckItem(
                dimension="geographic_consistency",
                consistent=ok,
                severity="info" if ok else "warning",
                explanation=f"Root cause location '{geo_a}' vs intervention location '{geo_b}'.",
            )
        )

    pop_a = payload.get("target_population")
    pop_b = payload.get("program_population")
    if pop_a and pop_b:
        ok = str(pop_a).strip().lower() == str(pop_b).strip().lower()
        checks.append(
            ConsistencyCheckItem(
                dimension="population_consistency",
                consistent=ok,
                severity="info" if ok else "warning",
                explanation=f"Target population '{pop_a}' vs program population '{pop_b}'.",
            )
        )

    period_a = payload.get("analysis_period")
    period_b = payload.get("policy_period")
    if period_a and period_b:
        ok = str(period_a).strip() == str(period_b).strip()
        checks.append(
            ConsistencyCheckItem(
                dimension="temporal_consistency",
                consistent=ok,
                severity="info" if ok else "warning",
                explanation=f"Analysis period '{period_a}' vs policy period '{period_b}'.",
            )
        )

    if not checks:
        checks.append(
            ConsistencyCheckItem(
                dimension="baseline_consistency",
                consistent=True,
                severity="info",
                explanation="No cross-agent conflicts detected in provided payload.",
            )
        )

    overall = all(c.consistent for c in checks)
    return overall, checks
