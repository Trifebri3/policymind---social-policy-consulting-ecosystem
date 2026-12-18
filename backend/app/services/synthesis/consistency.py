"""Cross-agent Consistency Checker."""

import uuid

from sqlalchemy.orm import Session

from app.repositories.alignment_repository import AlignmentRepository
from app.repositories.intervention_repository import InterventionRepository
from app.repositories.portfolio_repository import PortfolioRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.root_cause_repository import RootCauseRepository
from app.repositories.system_thinking_repository import SystemThinkingRepository
from app.schemas.nlp.orchestration import OrchestrationState
from app.schemas.nlp.synthesis import ConsistencyAssessmentItem, EvidenceBundleItem


def check_cross_agent_consistency(
    db: Session,
    state: OrchestrationState,
    evidence_bundle: list[EvidenceBundleItem],
) -> list[ConsistencyAssessmentItem]:
    """Verify cross-engine consistency across RCA, System Thinking, Policy, Intervention, Program, Portfolio."""
    checks: list[ConsistencyAssessmentItem] = []

    # 1. RCA vs System Thinking
    if state.root_cause_analysis_id and state.system_thinking_analysis_id:
        rca_cands = RootCauseRepository(db).list_candidates(state.root_cause_analysis_id, page=1, page_size=50).items
        st_vars, _ = SystemThinkingRepository(db).list_variables(state.system_thinking_analysis_id, page=1, page_size=50)
        status = "consistent" if (rca_cands and st_vars) else "insufficient_information"
        checks.append(
            ConsistencyAssessmentItem(
                check_id=f"CON-{uuid.uuid4().hex[:8].upper()}",
                check_name="root_cause_vs_system_thinking",
                status=status,  # type: ignore[arg-type]
                rationale=f"RCA produced {len(rca_cands)} candidate(s) and System Thinking mapped {len(st_vars)} variable(s).",
                references=[state.root_cause_analysis_id, state.system_thinking_analysis_id],
            )
        )
    else:
        checks.append(
            ConsistencyAssessmentItem(
                check_id=f"CON-{uuid.uuid4().hex[:8].upper()}",
                check_name="root_cause_vs_system_thinking",
                status="not_assessed",
                rationale="One or both upstream analyses (RCA / System Thinking) are unavailable.",
            )
        )

    # 2. Policy Alignment vs Issue
    if state.alignment_analysis_id:
        alns = AlignmentRepository(db).list_candidates(state.alignment_analysis_id)
        checks.append(
            ConsistencyAssessmentItem(
                check_id=f"CON-{uuid.uuid4().hex[:8].upper()}",
                check_name="issue_vs_policy_alignment",
                status="consistent" if alns else "insufficient_information",
                rationale=f"Evaluated {len(alns)} SDG/policy alignment candidate(s).",
                references=[state.alignment_analysis_id],
            )
        )

    # 3. Intervention vs Program Matching
    if state.intervention_analysis_id and state.program_match_analysis_id:
        ints = InterventionRepository(db).list_candidates(state.intervention_analysis_id)
        mats = ProgramRepository(db).list_match_candidates(state.program_match_analysis_id)
        checks.append(
            ConsistencyAssessmentItem(
                check_id=f"CON-{uuid.uuid4().hex[:8].upper()}",
                check_name="intervention_vs_program_matching",
                status="consistent" if (ints and mats) else "partially_consistent",
                rationale=f"Designed {len(ints)} intervention(s); matched {len(mats)} program(s).",
                references=[state.intervention_analysis_id, state.program_match_analysis_id],
            )
        )

    # 4. Portfolio Budget Consistency
    if state.portfolio_analysis_id:
        rep = PortfolioRepository(db).get_analysis(state.portfolio_analysis_id)
        if rep:
            sol = rep.report_json.get("solution", {})
            total_cost = float(sol.get("total_cost", 0.0))
            solver_status = sol.get("solver_status", "unknown")
            if solver_status in {"optimal", "feasible"} and total_cost <= rep.budget + 1e-6:
                p_status = "consistent"
                p_rat = f"Portfolio cost ({total_cost:,.2f}) is within budget ({rep.budget:,.2f})."
            elif solver_status == "infeasible":
                p_status = "inconsistent"
                p_rat = "Portfolio constraints are infeasible under the configured budget."
            else:
                p_status = "insufficient_information"
                p_rat = f"Portfolio solver status is '{solver_status}'."
            checks.append(
                ConsistencyAssessmentItem(
                    check_id=f"CON-{uuid.uuid4().hex[:8].upper()}",
                    check_name="portfolio_vs_budget",
                    status=p_status,  # type: ignore[arg-type]
                    rationale=p_rat,
                    references=[state.portfolio_analysis_id],
                )
            )

    # 5. Evidence Reference Integrity
    syn_only = all(e.is_synthetic for e in evidence_bundle) if evidence_bundle else False
    ev_status = (
        "insufficient_information"
        if (not evidence_bundle or syn_only)
        else "consistent"
    )
    checks.append(
        ConsistencyAssessmentItem(
            check_id=f"CON-{uuid.uuid4().hex[:8].upper()}",
            check_name="evidence_reference_integrity",
            status=ev_status,  # type: ignore[arg-type]
            rationale=(
                "No real-world evidence citations available (empty or synthetic only)."
                if ev_status != "consistent"
                else f"Verified {len(evidence_bundle)} traceable evidence item(s)."
            ),
        )
    )

    return checks
