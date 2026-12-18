"""Intervention Design & Strategy Generation API endpoints (Sprint 6B)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.db.neo4j import Neo4jManager
from app.infrastructure.neo4j.neo4j_client import Neo4jGraphClient
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.interventions import (
    CompareInterventionsRequest,
    FeasibilityAssessRequest,
    FeasibilityAssessmentItem,
    InterventionAnalyzeRequest,
    InterventionCandidateSchema,
    InterventionComparisonResponse,
    InterventionGenerateRequest,
    InterventionPointIdentifyRequest,
    InterventionPointSchema,
    InterventionReportSchema,
    InterventionReviewRequest,
    InterventionReviewSchema,
    MonitoringIndicatorCreateRequest,
    MonitoringIndicatorSchema,
    PaginatedInterventionAnalysesResponse,
    RiskAssessRequest,
    RiskItemSchema,
    TheoryOfChangeSchema,
)
from app.services.graph.graph_repository import Neo4jGraphRepository
from app.services.interventions.context_resolver import InterventionError
from app.services.interventions.intervention_service import InterventionService
from app.services.root_cause.issue_resolver import RootCauseError

router = APIRouter(prefix="/interventions", tags=["Intervention Design"])


def get_intervention_service(
    request: Request,
    db: Session = Depends(get_db),
) -> InterventionService:
    settings: Settings = request.app.state.settings
    graph_repo = getattr(request.app.state, "graph_repo", None)
    if graph_repo is None:
        neo4j_mgr: Neo4jManager = request.app.state.neo4j
        graph_repo = Neo4jGraphRepository(Neo4jGraphClient(neo4j_mgr.driver))
    return InterventionService(settings=settings, db=db, graph_repo=graph_repo)


def _err(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.post("/analyze", response_model=InterventionReportSchema, summary="Run Intervention Design & Strategy pipeline")
def analyze_interventions(
    payload: InterventionAnalyzeRequest,
    service: InterventionService = Depends(get_intervention_service),
):
    try:
        return service.analyze(payload)
    except (InterventionError, RootCauseError) as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/analyses", response_model=PaginatedInterventionAnalysesResponse, summary="List intervention analyses")
def list_analyses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: InterventionService = Depends(get_intervention_service),
) -> PaginatedInterventionAnalysesResponse:
    return service.list_analyses(page=page, page_size=page_size)


@router.get("/analyses/{analysis_id}", response_model=InterventionReportSchema, summary="Get intervention analysis details")
def get_analysis(analysis_id: str, service: InterventionService = Depends(get_intervention_service)):
    try:
        return service.get_report(analysis_id)
    except InterventionError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post("/points/identify", response_model=list[InterventionPointSchema], summary="Identify intervention points")
def identify_points(
    payload: InterventionPointIdentifyRequest,
    service: InterventionService = Depends(get_intervention_service),
):
    try:
        return service.identify_points_adhoc(payload)
    except (InterventionError, RootCauseError) as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/points",
    response_model=list[InterventionPointSchema],
    summary="List identified intervention points",
)
def list_points(analysis_id: str, service: InterventionService = Depends(get_intervention_service)):
    try:
        return service.list_points(analysis_id)
    except InterventionError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post("/generate", response_model=list[InterventionCandidateSchema], summary="Generate intervention alternatives")
def generate_candidates(
    payload: InterventionGenerateRequest,
    service: InterventionService = Depends(get_intervention_service),
):
    try:
        return service.generate_for_analysis(payload)
    except (InterventionError, RootCauseError) as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/candidates",
    response_model=list[InterventionCandidateSchema],
    summary="List intervention candidates",
)
def list_candidates(analysis_id: str, service: InterventionService = Depends(get_intervention_service)):
    try:
        return service.list_candidates(analysis_id)
    except InterventionError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/candidates/{intervention_id}",
    response_model=InterventionCandidateSchema,
    summary="Get intervention candidate details",
)
def get_candidate(intervention_id: str, service: InterventionService = Depends(get_intervention_service)):
    try:
        return service.get_candidate(intervention_id)
    except InterventionError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post(
    "/candidates/{intervention_id}/feasibility",
    response_model=list[FeasibilityAssessmentItem],
    summary="Assess 6-dimension feasibility",
)
def assess_feasibility(
    intervention_id: str,
    payload: FeasibilityAssessRequest,
    service: InterventionService = Depends(get_intervention_service),
):
    try:
        return service.assess_feasibility(intervention_id, payload)
    except InterventionError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post(
    "/candidates/{intervention_id}/risks",
    response_model=list[RiskItemSchema],
    summary="Assess implementation risks",
)
def assess_risks(
    intervention_id: str,
    payload: RiskAssessRequest,
    service: InterventionService = Depends(get_intervention_service),
):
    try:
        return service.assess_risks(intervention_id, payload)
    except InterventionError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post(
    "/candidates/{intervention_id}/theory-of-change",
    response_model=TheoryOfChangeSchema,
    summary="Build and version Theory of Change",
)
def build_toc(intervention_id: str, service: InterventionService = Depends(get_intervention_service)):
    try:
        return service.build_toc(intervention_id)
    except InterventionError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/candidates/{intervention_id}/theory-of-change",
    response_model=TheoryOfChangeSchema,
    summary="Get Theory of Change",
)
def get_toc(intervention_id: str, service: InterventionService = Depends(get_intervention_service)):
    try:
        return service.get_toc(intervention_id)
    except InterventionError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post(
    "/candidates/{intervention_id}/indicators",
    response_model=MonitoringIndicatorSchema,
    summary="Add MEL monitoring indicator",
)
def add_indicator(
    intervention_id: str,
    payload: MonitoringIndicatorCreateRequest,
    service: InterventionService = Depends(get_intervention_service),
):
    try:
        return service.add_indicator(intervention_id, payload)
    except InterventionError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post("/compare", response_model=InterventionComparisonResponse, summary="Compare intervention alternatives")
def compare(
    payload: CompareInterventionsRequest,
    service: InterventionService = Depends(get_intervention_service),
):
    try:
        return service.compare(payload)
    except InterventionError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.patch(
    "/candidates/{intervention_id}/review",
    response_model=InterventionReviewSchema,
    summary="Expert review of an intervention candidate",
)
def review_candidate(
    intervention_id: str,
    payload: InterventionReviewRequest,
    service: InterventionService = Depends(get_intervention_service),
):
    try:
        return service.review_candidate(intervention_id, payload)
    except InterventionError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/report",
    response_model=InterventionReportSchema,
    summary="Get full auditable Intervention Strategy Report",
)
def get_report(analysis_id: str, service: InterventionService = Depends(get_intervention_service)):
    try:
        return service.get_report(analysis_id)
    except InterventionError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)
