"""Google OR-Tools CP-SAT portfolio optimizer with integer scaling and infeasibility diagnosis."""

from datetime import datetime, timezone
import time
from typing import Protocol
import uuid

import ortools
from ortools.sat.python import cp_model

from app.schemas.nlp.portfolio import (
    ConstraintStatusItem,
    InfeasibilityDiagnostics,
    ObjectiveConfig,
    PortfolioConstraintSpec,
    PortfolioSolutionSchema,
    SelectedProgramExplain,
    SolverStatus,
    UnselectedProgramExplain,
)
from app.services.portfolio.contribution_matrix_builder import EligibleMatrixData

SCALING_FACTOR = 1000
PORTFOLIO_MODEL_VERSION = "portfolio-cpsat-7b-v1.0"


class PortfolioSolver(Protocol):
    """Solver abstraction so optimization logic is not tightly coupled to a single provider."""

    def solve(self, **kwargs) -> PortfolioSolutionSchema: ...


def _map_cp_status(status: int) -> SolverStatus:
    if status == cp_model.OPTIMAL:
        return "optimal"
    if status == cp_model.FEASIBLE:
        return "feasible"
    if status == cp_model.INFEASIBLE:
        return "infeasible"
    if status == cp_model.MODEL_INVALID:
        return "model_invalid"
    return "unknown"


class OrToolsCpSatPortfolioSolver:
    """CP-SAT binary program selection solver with capped coverage and assumption-based diagnostics."""

    def solve(
        self,
        *,
        analysis_id: str,
        scenario_id: str | None = None,
        budget: float,
        all_program_ids: list[str],
        all_program_costs: dict[str, float | None],
        matrix_data: EligibleMatrixData,
        issue_priorities: dict[str, float],
        constraints: list[PortfolioConstraintSpec],
        objective_config: ObjectiveConfig,
        time_limit_seconds: float = 5.0,
    ) -> PortfolioSolutionSchema:
        t0 = time.perf_counter()
        solution_id = f"PSOL-{uuid.uuid4().hex[:10].upper()}"

        model = cp_model.CpModel()
        eligible = matrix_data.eligible_program_ids
        x: dict[str, cp_model.IntVar] = {pid: model.NewBoolVar(f"x_{pid}") for pid in eligible}
        y: dict[str, cp_model.IntVar] = {
            iid: model.NewIntVar(0, SCALING_FACTOR, f"y_{iid}") for iid in issue_priorities
        }

        # Coverage linking constraints: y_i <= sum_j (a_ij * x_j), capped at SCALING_FACTOR (1.0)
        for iid in issue_priorities:
            terms = []
            for pid in eligible:
                a_ij = matrix_data.matrix.get(pid, {}).get(iid, 0.0)
                if a_ij > 0:
                    terms.append(round(a_ij * SCALING_FACTOR) * x[pid])
            if terms:
                model.Add(y[iid] <= sum(terms))
            else:
                model.Add(y[iid] == 0)

        # Track assumptions for infeasibility diagnosis
        assumption_map: dict[int, str] = {}

        # Hard budget constraint: sum_j c_j * x_j <= B
        scaled_budget = round(budget * SCALING_FACTOR)
        b_lit = model.NewBoolVar("asm_budget")
        assumption_map[b_lit.Index()] = "HARD_BUDGET"
        model.AddAssumption(b_lit)
        cost_terms = [round(matrix_data.program_costs[pid] * SCALING_FACTOR) * x[pid] for pid in eligible]
        if cost_terms:
            model.Add(sum(cost_terms) <= scaled_budget).OnlyEnforceIf(b_lit)

        # Additional configurable constraints
        for con in constraints:
            if con.importance != "hard":
                continue
            asm = model.NewBoolVar(f"asm_{con.constraint_id}")
            assumption_map[asm.Index()] = con.constraint_id
            model.AddAssumption(asm)

            if con.constraint_type == "dependency" and len(con.program_ids) >= 2:
                prereq, dep = con.program_ids[0], con.program_ids[1]
                if dep in x and prereq in x:
                    model.Add(x[dep] <= x[prereq]).OnlyEnforceIf(asm)
                elif dep in x and prereq not in x:
                    model.Add(x[dep] == 0).OnlyEnforceIf(asm)

            elif con.constraint_type == "mutual_exclusion" and len(con.program_ids) >= 2:
                present = [x[pid] for pid in con.program_ids if pid in x]
                if len(present) >= 2:
                    model.Add(sum(present) <= 1).OnlyEnforceIf(asm)

            elif con.constraint_type == "min_issue_coverage" and con.issue_id in y and con.target_value is not None:
                model.Add(y[con.issue_id] >= round(con.target_value * SCALING_FACTOR)).OnlyEnforceIf(asm)

        # Objective: weighted coverage (+ optional budget efficiency term)
        obj_terms = []
        for iid, weight in issue_priorities.items():
            obj_terms.append(round(weight * objective_config.coverage_weight * SCALING_FACTOR) * y[iid])

        if objective_config.mode == "multi_objective" and objective_config.budget_efficiency_weight > 0 and budget > 0:
            for pid in eligible:
                norm_cost = matrix_data.program_costs[pid] / budget
                penalty = round(norm_cost * objective_config.budget_efficiency_weight * SCALING_FACTOR * SCALING_FACTOR)
                if penalty > 0:
                    obj_terms.append(-penalty * x[pid])

        model.Maximize(sum(obj_terms) if obj_terms else 0)

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = time_limit_seconds
        solver.parameters.num_search_workers = 1
        raw_status = solver.Solve(model)
        mapped_status = _map_cp_status(raw_status)
        runtime_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        selected: list[SelectedProgramExplain] = []
        unselected: list[UnselectedProgramExplain] = []
        issue_cov: dict[str, float] = {iid: 0.0 for iid in issue_priorities}
        total_cost = 0.0
        obj_val: float | None = None
        best_bound: float | None = None
        con_statuses: list[ConstraintStatusItem] = []

        if mapped_status in {"optimal", "feasible"}:
            obj_val = round(solver.ObjectiveValue() / (SCALING_FACTOR * SCALING_FACTOR), 4)
            best_bound = round(solver.BestObjectiveBound() / (SCALING_FACTOR * SCALING_FACTOR), 4)

            for iid in issue_priorities:
                issue_cov[iid] = round(solver.Value(y[iid]) / SCALING_FACTOR, 4)

            for pid in all_program_ids:
                pname = matrix_data.program_names.get(pid, pid)
                if pid not in eligible:
                    unselected.append(
                        UnselectedProgramExplain(
                            program_id=pid,
                            program_name=pname,
                            cost=all_program_costs.get(pid),
                            exclusion_reason=matrix_data.excluded_reasons.get(pid, "Ineligible."),
                        )
                    )
                    continue
                if solver.Value(x[pid]) == 1:
                    pcost = matrix_data.program_costs[pid]
                    total_cost += pcost
                    selected.append(
                        SelectedProgramExplain(
                            program_id=pid,
                            program_name=pname,
                            cost=pcost,
                            selection_reason="Selected by CP-SAT to maximize weighted coverage within constraints.",
                            issue_contributions=matrix_data.matrix.get(pid, {}),
                        )
                    )
                else:
                    unselected.append(
                        UnselectedProgramExplain(
                            program_id=pid,
                            program_name=pname,
                            cost=matrix_data.program_costs[pid],
                            exclusion_reason=(
                                "Not selected under current budget/constraints; does not imply ineffectiveness."
                            ),
                        )
                    )

            con_statuses.append(
                ConstraintStatusItem(
                    constraint_id="HARD_BUDGET",
                    name="Hard Budget Cap",
                    constraint_type="budget",
                    importance="hard",
                    satisfied=total_cost <= budget + 1e-6,
                    binding=abs(budget - total_cost) < 1e-6,
                    detail=f"Used {total_cost:,.2f} of {budget:,.2f}.",
                )
            )
            for con in constraints:
                con_statuses.append(
                    ConstraintStatusItem(
                        constraint_id=con.constraint_id,
                        name=con.name,
                        constraint_type=con.constraint_type,
                        importance=con.importance,
                        satisfied=True,
                        binding=False,
                        detail=con.explanation or "Satisfied.",
                    )
                )

            diagnostics = InfeasibilityDiagnostics(
                is_infeasible=False,
                is_timeout=(mapped_status == "feasible"),
                excluded_missing_cost_programs=matrix_data.excluded_missing_cost,
                excluded_missing_contribution_programs=matrix_data.excluded_missing_contribution,
            )
        else:
            # Infeasible or timeout (unknown)
            is_inf = mapped_status == "infeasible"
            is_to = mapped_status == "unknown"
            conflicting_ids: list[str] = []
            reasons: list[str] = []
            if is_inf:
                try:
                    suff = solver.SufficientAssumptionsForInfeasibility()
                    conflicting_ids = [assumption_map[idx] for idx in suff if idx in assumption_map]
                except Exception:
                    conflicting_ids = []
                reasons.append(
                    "Hard constraints cannot be satisfied simultaneously under current budget and eligible programs."
                )
            elif is_to:
                reasons.append(
                    f"Solver reached time limit ({time_limit_seconds}s) without proving optimality or infeasibility."
                )
            if not eligible:
                reasons.append("No eligible programs with both known cost and valid contributions.")

            for pid in all_program_ids:
                unselected.append(
                    UnselectedProgramExplain(
                        program_id=pid,
                        program_name=matrix_data.program_names.get(pid, pid),
                        cost=all_program_costs.get(pid),
                        exclusion_reason=matrix_data.excluded_reasons.get(
                            pid, f"Optimization did not produce a selected portfolio (status: {mapped_status})."
                        ),
                    )
                )

            diagnostics = InfeasibilityDiagnostics(
                is_infeasible=is_inf,
                is_timeout=is_to,
                reasons=reasons,
                conflicting_constraint_ids=conflicting_ids,
                excluded_missing_cost_programs=matrix_data.excluded_missing_cost,
                excluded_missing_contribution_programs=matrix_data.excluded_missing_contribution,
            )

        return PortfolioSolutionSchema(
            solution_id=solution_id,
            analysis_id=analysis_id,
            scenario_id=scenario_id,
            solver_name="OR-Tools CP-SAT",
            solver_version=ortools.__version__,
            solver_status=mapped_status,
            objective_value=obj_val,
            best_bound=best_bound,
            runtime_ms=runtime_ms,
            scaling_factor=SCALING_FACTOR,
            total_cost=round(total_cost, 2),
            budget_limit=budget,
            selected_programs=selected,
            unselected_programs=unselected,
            issue_coverage=issue_cov,
            uncovered_issues=[iid for iid, cov in issue_cov.items() if cov <= 0.0],
            constraint_statuses=con_statuses,
            diagnostics=diagnostics,
            validation_status="unvalidated",
            review_status="pending",
            created_at=datetime.now(timezone.utc),
        )
