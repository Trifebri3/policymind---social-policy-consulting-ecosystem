"""SQLAlchemy repository for Sprint 7B Program Portfolio Optimization."""

from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    OptimizationRunRecord,
    PortfolioAnalysisRecord,
    PortfolioReviewRecord,
    PortfolioScenarioRecord,
    PortfolioSolutionRecord,
    ProgramContributionRecord,
)
from app.schemas.nlp.portfolio import (
    ConstraintStatusItem,
    ContributionCellInput,
    InfeasibilityDiagnostics,
    ObjectiveConfig,
    PortfolioAnalysisSummary,
    PortfolioConstraintSpec,
    PortfolioReviewRequest,
    PortfolioReviewSchema,
    PortfolioScenarioCreateRequest,
    PortfolioScenarioSchema,
    PortfolioSolutionSchema,
    SelectedProgramExplain,
    UnselectedProgramExplain,
)


class PortfolioRepository:
    """Authoritative persistence layer for portfolio analyses, scenarios, solutions, runs, and reviews."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save_analysis(
        self,
        *,
        analysis_id: str,
        name: str,
        budget: float,
        currency: str,
        issue_priorities: dict[str, float],
        objective_config: ObjectiveConfig,
        constraints: list[PortfolioConstraintSpec],
        contributions: list[ContributionCellInput],
        dataset_snapshot: dict[str, Any],
        report_json: dict[str, Any],
        model_version: str,
        created_by: str,
    ) -> PortfolioAnalysisRecord:
        rec = PortfolioAnalysisRecord(
            analysis_id=analysis_id,
            name=name,
            budget=budget,
            currency=currency,
            issue_priorities_json=issue_priorities,
            objective_config_json=objective_config.model_dump(),
            constraints_json=[c.model_dump() for c in constraints],
            dataset_snapshot_json=dataset_snapshot,
            report_json=report_json,
            model_version=model_version,
            created_by=created_by,
        )
        self.db.add(rec)
        for cell in contributions:
            self.db.add(
                ProgramContributionRecord(
                    contribution_id=f"PCON-{uuid.uuid4().hex[:10].upper()}",
                    analysis_id=analysis_id,
                    program_id=cell.program_id,
                    issue_id=cell.issue_id,
                    contribution_value=cell.contribution_value,
                    evidence_ids_json=cell.evidence_ids,
                    assessment_method=cell.assessment_method,
                    assessment_rationale=cell.assessment_rationale,
                    validation_status=cell.validation_status,
                    reviewer_id=cell.reviewer_id,
                )
            )
        self.db.commit()
        return rec

    def update_analysis_report(self, analysis_id: str, report_json: dict[str, Any]) -> None:
        rec = self.get_analysis(analysis_id)
        if rec:
            rec.report_json = report_json
            self.db.commit()

    def get_analysis(self, analysis_id: str) -> PortfolioAnalysisRecord | None:
        return self.db.execute(
            select(PortfolioAnalysisRecord).where(PortfolioAnalysisRecord.analysis_id == analysis_id)
        ).scalar_one_or_none()

    def list_analyses(self, page: int = 1, page_size: int = 20) -> tuple[list[PortfolioAnalysisSummary], int]:
        total = self.db.execute(select(func.count(PortfolioAnalysisRecord.id))).scalar_one()
        rows = self.db.execute(
            select(PortfolioAnalysisRecord)
            .order_by(PortfolioAnalysisRecord.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
        items = [
            PortfolioAnalysisSummary(
                analysis_id=r.analysis_id,
                name=r.name,
                budget=r.budget,
                currency=r.currency,
                model_version=r.model_version,
                validation_status=r.validation_status,
                created_at=r.created_at,
            )
            for r in rows
        ]
        return items, total

    def create_scenario(self, req: PortfolioScenarioCreateRequest) -> PortfolioScenarioSchema:
        sid = f"PSCN-{uuid.uuid4().hex[:10].upper()}"
        rec = PortfolioScenarioRecord(
            scenario_id=sid,
            analysis_id=req.analysis_id,
            name=req.name,
            scenario_type=req.scenario_type,
            description=req.description,
            budget=req.budget,
            issue_weights_json=req.issue_weights,
            contribution_snapshot_json=[c.model_dump() for c in req.contributions],
            program_cost_snapshot_json=req.program_costs,
            constraint_config_json=[c.model_dump() for c in req.constraints],
            objective_config_json=req.objective_config.model_dump(),
            assumptions_json=req.assumptions,
            created_by=req.created_by,
        )
        self.db.add(rec)
        self.db.commit()
        self.db.refresh(rec)
        return self.to_scenario_schema(rec)

    def get_scenario(self, scenario_id: str) -> PortfolioScenarioRecord | None:
        return self.db.execute(
            select(PortfolioScenarioRecord).where(PortfolioScenarioRecord.scenario_id == scenario_id)
        ).scalar_one_or_none()

    def to_scenario_schema(self, r: PortfolioScenarioRecord) -> PortfolioScenarioSchema:
        return PortfolioScenarioSchema(
            scenario_id=r.scenario_id,
            analysis_id=r.analysis_id,
            name=r.name,
            scenario_type=r.scenario_type,  # type: ignore[arg-type]
            description=r.description,
            budget=r.budget,
            issue_weights=dict(r.issue_weights_json),
            program_costs=dict(r.program_cost_snapshot_json),
            constraints=[PortfolioConstraintSpec(**c) for c in r.constraint_config_json],
            objective_config=ObjectiveConfig(**r.objective_config_json),
            assumptions=list(r.assumptions_json),
            version=r.version,
            created_at=r.created_at,
        )

    def save_solution_and_run(
        self,
        *,
        sol: PortfolioSolutionSchema,
        model_version: str,
        dataset_snapshot: dict[str, Any],
        constraint_snapshot: list[dict[str, Any]],
        objective_config: dict[str, Any],
    ) -> None:
        self.db.add(
            PortfolioSolutionRecord(
                solution_id=sol.solution_id,
                analysis_id=sol.analysis_id,
                scenario_id=sol.scenario_id,
                solver_status=sol.solver_status,
                objective_value=sol.objective_value,
                best_bound=sol.best_bound,
                total_cost=sol.total_cost,
                selected_programs_json=[s.model_dump() for s in sol.selected_programs],
                unselected_programs_json=[u.model_dump() for u in sol.unselected_programs],
                issue_coverage_json=sol.issue_coverage,
                constraint_statuses_json=[c.model_dump() for c in sol.constraint_statuses],
                diagnostics_json=sol.diagnostics.model_dump(),
                validation_status=sol.validation_status,
                review_status=sol.review_status,
            )
        )
        self.db.add(
            OptimizationRunRecord(
                run_id=f"ORUN-{uuid.uuid4().hex[:10].upper()}",
                solution_id=sol.solution_id,
                solver_name=sol.solver_name,
                solver_version=sol.solver_version,
                solver_status=sol.solver_status,
                runtime_ms=sol.runtime_ms,
                scaling_factor=sol.scaling_factor,
                model_version=model_version,
                dataset_snapshot_json=dataset_snapshot,
                constraint_snapshot_json=constraint_snapshot,
                objective_config_json=objective_config,
            )
        )
        self.db.commit()

    def get_solution(self, solution_id: str) -> PortfolioSolutionSchema | None:
        r = self.db.execute(
            select(PortfolioSolutionRecord).where(PortfolioSolutionRecord.solution_id == solution_id)
        ).scalar_one_or_none()
        if r is None:
            return None
        run = self.db.execute(
            select(OptimizationRunRecord).where(OptimizationRunRecord.solution_id == solution_id)
        ).scalar_one_or_none()
        an = self.get_analysis(r.analysis_id)
        return PortfolioSolutionSchema(
            solution_id=r.solution_id,
            analysis_id=r.analysis_id,
            scenario_id=r.scenario_id,
            solver_name=run.solver_name if run else "OR-Tools CP-SAT",
            solver_version=run.solver_version if run else "unknown",
            solver_status=r.solver_status,  # type: ignore[arg-type]
            objective_value=r.objective_value,
            best_bound=r.best_bound,
            runtime_ms=run.runtime_ms if run else 0.0,
            scaling_factor=run.scaling_factor if run else 1000,
            total_cost=r.total_cost,
            budget_limit=an.budget if an else 0.0,
            selected_programs=[SelectedProgramExplain(**x) for x in r.selected_programs_json],
            unselected_programs=[UnselectedProgramExplain(**x) for x in r.unselected_programs_json],
            issue_coverage=dict(r.issue_coverage_json),
            uncovered_issues=[k for k, v in r.issue_coverage_json.items() if v <= 0.0],
            constraint_statuses=[ConstraintStatusItem(**c) for c in r.constraint_statuses_json],
            diagnostics=InfeasibilityDiagnostics(**r.diagnostics_json),
            validation_status=r.validation_status,
            review_status=r.review_status,
            created_at=r.created_at,
        )

    def review_solution(self, solution_id: str, req: PortfolioReviewRequest) -> PortfolioReviewSchema | None:
        rec = self.db.execute(
            select(PortfolioSolutionRecord).where(PortfolioSolutionRecord.solution_id == solution_id)
        ).scalar_one_or_none()
        if rec is None:
            return None
        prev = rec.review_status
        rec.review_status = req.decision
        rec.validation_status = req.validation_status
        rev = PortfolioReviewRecord(
            review_id=f"PORV-{uuid.uuid4().hex[:10].upper()}",
            solution_id=solution_id,
            reviewer_id=req.reviewer_id,
            decision=req.decision,
            previous_status=prev,
            new_status=req.decision,
            reviewer_notes=req.reviewer_notes,
        )
        self.db.add(rev)
        self.db.commit()
        self.db.refresh(rev)
        return PortfolioReviewSchema(
            review_id=rev.review_id,
            solution_id=rev.solution_id,
            reviewer_id=rev.reviewer_id,
            decision=rev.decision,
            previous_status=rev.previous_status,
            new_status=rev.new_status,
            reviewer_notes=rev.reviewer_notes,
            created_at=rev.created_at,
        )
