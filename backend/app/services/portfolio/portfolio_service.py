"""Orchestration service for Sprint 7B Program Portfolio Optimization Engine."""

from datetime import datetime, timezone
from typing import Any
import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.repositories.portfolio_repository import PortfolioRepository
from app.repositories.program_repository import ProgramRepository
from app.schemas.nlp.portfolio import (
    ContributionCellInput,
    ObjectiveConfig,
    OptimizeRequest,
    PaginatedPortfolioAnalysesResponse,
    PortfolioAnalyzeRequest,
    PortfolioConstraintSpec,
    PortfolioReportSchema,
    PortfolioReviewRequest,
    PortfolioReviewSchema,
    PortfolioScenarioCreateRequest,
    PortfolioScenarioSchema,
    PortfolioSolutionSchema,
    ScenarioCompareRequest,
    SensitivityRequest,
)
from app.services.portfolio.contribution_matrix_builder import build_contribution_matrix
from app.services.portfolio.ortools_solver import (
    PORTFOLIO_MODEL_VERSION,
    OrToolsCpSatPortfolioSolver,
)


class PortfolioError(Exception):
    """Structured error raised by Sprint 7B Portfolio services."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


class PortfolioService:
    """Coordinates portfolio modeling, CP-SAT optimization, scenarios, sensitivity, and review."""

    def __init__(self, settings: Settings, db: Session) -> None:
        self.settings = settings
        self.db = db
        self.repo = PortfolioRepository(db)
        self.prog_repo = ProgramRepository(db)
        self.solver = OrToolsCpSatPortfolioSolver()

    def _resolve_program_names_and_costs(
        self, program_ids: list[str], override_costs: dict[str, float | None]
    ) -> tuple[dict[str, str], dict[str, float | None]]:
        names: dict[str, str] = {}
        costs: dict[str, float | None] = {}
        for pid in program_ids:
            rec = self.prog_repo.get_program(pid)
            names[pid] = rec.name if rec else pid
            if pid in override_costs:
                costs[pid] = override_costs[pid]
            else:
                costs[pid] = rec.budget if rec else None
        return names, costs

    def analyze(self, req: PortfolioAnalyzeRequest) -> PortfolioReportSchema:
        analysis_id = f"PORT-{uuid.uuid4().hex[:10].upper()}"
        names, costs = self._resolve_program_names_and_costs(req.program_ids, req.program_costs)

        matrix_data = build_contribution_matrix(
            program_ids=req.program_ids,
            program_names=names,
            program_costs=costs,
            issue_ids=list(req.issue_priorities.keys()),
            contributions=req.contributions,
            allow_unvalidated_contributions=req.allow_unvalidated_contributions,
        )

        sol = self.solver.solve(
            analysis_id=analysis_id,
            budget=req.budget,
            all_program_ids=req.program_ids,
            all_program_costs=costs,
            matrix_data=matrix_data,
            issue_priorities=req.issue_priorities,
            constraints=req.constraints,
            objective_config=req.objective_config,
            time_limit_seconds=req.time_limit_seconds,
        )

        snapshot = {
            "program_ids": req.program_ids,
            "program_names": names,
            "program_costs": costs,
            "contributions": [c.model_dump() for c in req.contributions],
            "allow_unvalidated_contributions": req.allow_unvalidated_contributions,
        }
        report = PortfolioReportSchema(
            analysis_id=analysis_id,
            name=req.name,
            budget=req.budget,
            currency=req.currency,
            solution=sol,
            assumptions=[
                "Issue coverage is capped at 1.0 (100%) per issue to prevent unbounded double counting.",
                "Contribution values represent assessed/estimated weights, not probabilities of success.",
            ],
            limitations=[
                "Optimization results are decision-support scenarios and do not constitute automated budget approval.",
                "Programs with missing costs or unvalidated contributions (when disallowed) are excluded from optimization.",
            ],
            model_version=PORTFOLIO_MODEL_VERSION,
            created_at=datetime.now(timezone.utc),
        )

        self.repo.save_analysis(
            analysis_id=analysis_id,
            name=req.name,
            budget=req.budget,
            currency=req.currency,
            issue_priorities=req.issue_priorities,
            objective_config=req.objective_config,
            constraints=req.constraints,
            contributions=req.contributions,
            dataset_snapshot=snapshot,
            report_json=report.model_dump(mode="json"),
            model_version=PORTFOLIO_MODEL_VERSION,
            created_by=req.created_by,
        )
        self.repo.save_solution_and_run(
            sol=sol,
            model_version=PORTFOLIO_MODEL_VERSION,
            dataset_snapshot=snapshot,
            constraint_snapshot=[c.model_dump() for c in req.constraints],
            objective_config=req.objective_config.model_dump(),
        )
        return report

    def list_analyses(self, page: int = 1, page_size: int = 20) -> PaginatedPortfolioAnalysesResponse:
        items, total = self.repo.list_analyses(page=page, page_size=page_size)
        return PaginatedPortfolioAnalysesResponse(items=items, total=total, page=page, page_size=page_size)

    def get_report(self, analysis_id: str) -> PortfolioReportSchema:
        rec = self.repo.get_analysis(analysis_id)
        if rec is None:
            raise PortfolioError("ANALYSIS_NOT_FOUND", f"Portfolio analysis '{analysis_id}' not found.", 404)
        return PortfolioReportSchema.model_validate(rec.report_json)

    def create_scenario(self, req: PortfolioScenarioCreateRequest) -> PortfolioScenarioSchema:
        return self.repo.create_scenario(req)

    def get_scenario(self, scenario_id: str) -> PortfolioScenarioSchema:
        rec = self.repo.get_scenario(scenario_id)
        if rec is None:
            raise PortfolioError("SCENARIO_NOT_FOUND", f"Scenario '{scenario_id}' not found.", 404)
        return self.repo.to_scenario_schema(rec)

    def optimize(self, req: OptimizeRequest) -> PortfolioSolutionSchema:
        an = self.repo.get_analysis(req.analysis_id)
        if an is None:
            raise PortfolioError("ANALYSIS_NOT_FOUND", f"Portfolio analysis '{req.analysis_id}' not found.", 404)

        snap = dict(an.dataset_snapshot_json)
        prog_ids: list[str] = list(snap.get("program_ids", []))
        names: dict[str, str] = dict(snap.get("program_names", {}))
        costs: dict[str, float | None] = dict(snap.get("program_costs", {}))
        contributions = [ContributionCellInput(**c) for c in snap.get("contributions", [])]
        allow_unval = bool(snap.get("allow_unvalidated_contributions", False))
        issue_priorities = dict(an.issue_priorities_json)
        constraints = [PortfolioConstraintSpec(**c) for c in an.constraints_json]
        obj_cfg = ObjectiveConfig(**an.objective_config_json)
        budget = an.budget

        if req.scenario_id:
            sc = self.repo.get_scenario(req.scenario_id)
            if sc is None:
                raise PortfolioError("SCENARIO_NOT_FOUND", f"Scenario '{req.scenario_id}' not found.", 404)
            budget = sc.budget
            if sc.issue_weights_json:
                issue_priorities = dict(sc.issue_weights_json)
            if sc.program_cost_snapshot_json:
                costs = dict(sc.program_cost_snapshot_json)
            if sc.contribution_snapshot_json:
                contributions = [ContributionCellInput(**c) for c in sc.contribution_snapshot_json]
            if sc.constraint_config_json:
                constraints = [PortfolioConstraintSpec(**c) for c in sc.constraint_config_json]
            obj_cfg = ObjectiveConfig(**sc.objective_config_json)

        matrix_data = build_contribution_matrix(
            program_ids=prog_ids,
            program_names=names,
            program_costs=costs,
            issue_ids=list(issue_priorities.keys()),
            contributions=contributions,
            allow_unvalidated_contributions=allow_unval,
        )
        sol = self.solver.solve(
            analysis_id=req.analysis_id,
            scenario_id=req.scenario_id,
            budget=budget,
            all_program_ids=prog_ids,
            all_program_costs=costs,
            matrix_data=matrix_data,
            issue_priorities=issue_priorities,
            constraints=constraints,
            objective_config=obj_cfg,
            time_limit_seconds=req.time_limit_seconds,
        )
        self.repo.save_solution_and_run(
            sol=sol,
            model_version=PORTFOLIO_MODEL_VERSION,
            dataset_snapshot=snap,
            constraint_snapshot=[c.model_dump() for c in constraints],
            objective_config=obj_cfg.model_dump(),
        )
        return sol

    def get_solution(self, solution_id: str) -> PortfolioSolutionSchema:
        sol = self.repo.get_solution(solution_id)
        if sol is None:
            raise PortfolioError("SOLUTION_NOT_FOUND", f"Solution '{solution_id}' not found.", 404)
        return sol

    def compare_scenarios(self, req: ScenarioCompareRequest) -> dict[str, Any]:
        results = []
        for sid in req.scenario_ids:
            sol = self.optimize(OptimizeRequest(analysis_id=req.analysis_id, scenario_id=sid))
            sc = self.get_scenario(sid)
            results.append(
                {
                    "scenario_id": sid,
                    "scenario_name": sc.name,
                    "scenario_type": sc.scenario_type,
                    "budget": sc.budget,
                    "solver_status": sol.solver_status,
                    "objective_value": sol.objective_value,
                    "total_cost": sol.total_cost,
                    "selected_program_ids": [p.program_id for p in sol.selected_programs],
                    "issue_coverage": sol.issue_coverage,
                }
            )
        return {"analysis_id": req.analysis_id, "scenarios": results}

    def run_sensitivity(self, req: SensitivityRequest) -> dict[str, Any]:
        an = self.repo.get_analysis(req.analysis_id)
        if an is None:
            raise PortfolioError("ANALYSIS_NOT_FOUND", f"Portfolio analysis '{req.analysis_id}' not found.", 404)
        snap = dict(an.dataset_snapshot_json)
        prog_ids: list[str] = list(snap.get("program_ids", []))
        names: dict[str, str] = dict(snap.get("program_names", {}))
        base_costs: dict[str, float | None] = dict(snap.get("program_costs", {}))
        contributions = [ContributionCellInput(**c) for c in snap.get("contributions", [])]
        allow_unval = bool(snap.get("allow_unvalidated_contributions", False))
        issue_priorities = dict(an.issue_priorities_json)
        constraints = [PortfolioConstraintSpec(**c) for c in an.constraints_json]
        obj_cfg = ObjectiveConfig(**an.objective_config_json)

        runs = []
        for b_mult in req.budget_multipliers:
            for c_mult in req.cost_multipliers:
                adj_costs = {k: (round(v * c_mult, 2) if v is not None else None) for k, v in base_costs.items()}
                matrix_data = build_contribution_matrix(
                    program_ids=prog_ids,
                    program_names=names,
                    program_costs=adj_costs,
                    issue_ids=list(issue_priorities.keys()),
                    contributions=contributions,
                    allow_unvalidated_contributions=allow_unval,
                )
                sol = self.solver.solve(
                    analysis_id=req.analysis_id,
                    budget=round(an.budget * b_mult, 2),
                    all_program_ids=prog_ids,
                    all_program_costs=adj_costs,
                    matrix_data=matrix_data,
                    issue_priorities=issue_priorities,
                    constraints=constraints,
                    objective_config=obj_cfg,
                )
                runs.append(
                    {
                        "budget_multiplier": b_mult,
                        "cost_multiplier": c_mult,
                        "budget": round(an.budget * b_mult, 2),
                        "solver_status": sol.solver_status,
                        "objective_value": sol.objective_value,
                        "total_cost": sol.total_cost,
                        "selected_program_ids": [p.program_id for p in sol.selected_programs],
                    }
                )
        return {
            "analysis_id": req.analysis_id,
            "method": "scenario_based_sensitivity_analysis",
            "runs": runs,
        }

    def review_solution(self, solution_id: str, req: PortfolioReviewRequest) -> PortfolioReviewSchema:
        if self.settings.app_env == "production":
            raise PortfolioError(
                "AUTHORIZATION_REQUIRED",
                "Portfolio solution review requires authenticated authorization in production.",
                403,
            )
        res = self.repo.review_solution(solution_id, req)
        if res is None:
            raise PortfolioError("SOLUTION_NOT_FOUND", f"Solution '{solution_id}' not found.", 404)
        return res
