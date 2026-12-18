"""Program Portfolio Optimization API endpoints (Sprint 7B)."""

from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.portfolio import (
    ConstraintStatusItem,
    InfeasibilityDiagnostics,
    OptimizeRequest,
    PaginatedPortfolioAnalysesResponse,
    PortfolioAnalyzeRequest,
    PortfolioReportSchema,
    PortfolioReviewRequest,
    PortfolioReviewSchema,
    PortfolioScenarioCreateRequest,
    PortfolioScenarioSchema,
    PortfolioSolutionSchema,
    ScenarioCompareRequest,
    SelectedProgramExplain,
    SensitivityRequest,
)
from app.services.portfolio.portfolio_service import PortfolioError, PortfolioService

router = APIRouter(prefix="/portfolio", tags=["Portfolio Optimization"])


def get_portfolio_service(
    request: Request,
    db: Session = Depends(get_db),
) -> PortfolioService:
    settings: Settings = request.app.state.settings
    return PortfolioService(settings=settings, db=db)


def _err(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.post("/analyze", response_model=PortfolioReportSchema, summary="Create and optimize a portfolio analysis")
def analyze_portfolio(
    payload: PortfolioAnalyzeRequest,
    service: PortfolioService = Depends(get_portfolio_service),
):
    try:
        return service.analyze(payload)
    except PortfolioError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/analyses", response_model=PaginatedPortfolioAnalysesResponse, summary="List portfolio analyses")
def list_analyses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: PortfolioService = Depends(get_portfolio_service),
) -> PaginatedPortfolioAnalysesResponse:
    return service.list_analyses(page=page, page_size=page_size)


@router.get("/analyses/{analysis_id}", response_model=PortfolioReportSchema, summary="Get portfolio analysis details")
def get_analysis(analysis_id: str, service: PortfolioService = Depends(get_portfolio_service)):
    try:
        return service.get_report(analysis_id)
    except PortfolioError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post("/scenarios", response_model=PortfolioScenarioSchema, summary="Create an immutable planning scenario")
def create_scenario(
    payload: PortfolioScenarioCreateRequest,
    service: PortfolioService = Depends(get_portfolio_service),
) -> PortfolioScenarioSchema:
    return service.create_scenario(payload)


@router.get("/scenarios/{scenario_id}", response_model=PortfolioScenarioSchema, summary="Get scenario snapshot")
def get_scenario(scenario_id: str, service: PortfolioService = Depends(get_portfolio_service)):
    try:
        return service.get_scenario(scenario_id)
    except PortfolioError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post("/optimize", response_model=PortfolioSolutionSchema, summary="Run CP-SAT optimization for analysis/scenario")
def optimize(payload: OptimizeRequest, service: PortfolioService = Depends(get_portfolio_service)):
    try:
        return service.optimize(payload)
    except PortfolioError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/solutions/{solution_id}", response_model=PortfolioSolutionSchema, summary="Get optimization solution")
def get_solution(solution_id: str, service: PortfolioService = Depends(get_portfolio_service)):
    try:
        return service.get_solution(solution_id)
    except PortfolioError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/solutions/{solution_id}/selected-programs",
    response_model=list[SelectedProgramExplain],
    summary="Get selected programs and explanations",
)
def get_selected_programs(solution_id: str, service: PortfolioService = Depends(get_portfolio_service)):
    try:
        return service.get_solution(solution_id).selected_programs
    except PortfolioError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/solutions/{solution_id}/coverage",
    response_model=dict[str, float],
    summary="Get issue coverage achieved by solution",
)
def get_solution_coverage(solution_id: str, service: PortfolioService = Depends(get_portfolio_service)):
    try:
        return service.get_solution(solution_id).issue_coverage
    except PortfolioError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/solutions/{solution_id}/constraints",
    response_model=list[ConstraintStatusItem],
    summary="Get constraint satisfaction and binding statuses",
)
def get_solution_constraints(solution_id: str, service: PortfolioService = Depends(get_portfolio_service)):
    try:
        return service.get_solution(solution_id).constraint_statuses
    except PortfolioError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/solutions/{solution_id}/diagnostics",
    response_model=InfeasibilityDiagnostics,
    summary="Get solver diagnostics and infeasibility reasons",
)
def get_solution_diagnostics(solution_id: str, service: PortfolioService = Depends(get_portfolio_service)):
    try:
        return service.get_solution(solution_id).diagnostics
    except PortfolioError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post("/compare", response_model=dict[str, Any], summary="Compare multiple planning scenarios")
def compare_scenarios(payload: ScenarioCompareRequest, service: PortfolioService = Depends(get_portfolio_service)):
    try:
        return service.compare_scenarios(payload)
    except PortfolioError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post("/sensitivity", response_model=dict[str, Any], summary="Run scenario-based sensitivity analysis")
def run_sensitivity(payload: SensitivityRequest, service: PortfolioService = Depends(get_portfolio_service)):
    try:
        return service.run_sensitivity(payload)
    except PortfolioError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.patch(
    "/solutions/{solution_id}/review",
    response_model=PortfolioReviewSchema,
    summary="Expert review of a portfolio solution",
)
def review_solution(
    solution_id: str,
    payload: PortfolioReviewRequest,
    service: PortfolioService = Depends(get_portfolio_service),
):
    try:
        return service.review_solution(solution_id, payload)
    except PortfolioError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/report",
    response_model=PortfolioReportSchema,
    summary="Get full auditable Portfolio Optimization Report",
)
def get_report(analysis_id: str, service: PortfolioService = Depends(get_portfolio_service)):
    try:
        return service.get_report(analysis_id)
    except PortfolioError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)
