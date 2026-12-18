"""System Thinking & Causal Loop Analysis API endpoints (Sprint 5B)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.db.neo4j import Neo4jManager
from app.infrastructure.neo4j.neo4j_client import Neo4jGraphClient
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.system_thinking import (
    CytoscapeDiagramResponse,
    FeedbackLoopSchema,
    LoopDetectRequest,
    LoopReviewRequest,
    ModelVersionCreateRequest,
    PaginatedLoopsResponse,
    PaginatedRelationshipsResponse,
    PaginatedSystemAnalysesResponse,
    PaginatedVariablesResponse,
    RelationshipReviewRequest,
    SystemModelVersionSchema,
    SystemThinkingAnalyzeRequest,
    SystemThinkingReportSchema,
    SystemValidationSchema,
    SystemVariableSchema,
    VariableExtractRequest,
    VariableReviewRequest,
)
from app.services.graph.graph_repository import Neo4jGraphRepository
from app.services.root_cause.issue_resolver import RootCauseError
from app.services.system_thinking.system_thinking_service import (
    SystemThinkingError,
    SystemThinkingService,
)

router = APIRouter(prefix="/system-thinking", tags=["System Thinking"])


def get_system_thinking_service(
    request: Request,
    db: Session = Depends(get_db),
) -> SystemThinkingService:
    settings: Settings = request.app.state.settings
    graph_repo = getattr(request.app.state, "graph_repo", None)
    if graph_repo is None:
        neo4j_mgr: Neo4jManager = request.app.state.neo4j
        graph_repo = Neo4jGraphRepository(Neo4jGraphClient(neo4j_mgr.driver))
    return SystemThinkingService(settings=settings, db=db, graph_repo=graph_repo)


def _error_response(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.post("/analyze", response_model=SystemThinkingReportSchema, summary="Run System Thinking & CLD analysis")
def analyze_system(
    payload: SystemThinkingAnalyzeRequest,
    service: SystemThinkingService = Depends(get_system_thinking_service),
):
    try:
        return service.analyze(payload)
    except (SystemThinkingError, RootCauseError) as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get("/analyses", response_model=PaginatedSystemAnalysesResponse, summary="List System Thinking analyses")
def list_analyses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: SystemThinkingService = Depends(get_system_thinking_service),
) -> PaginatedSystemAnalysesResponse:
    return service.list_analyses(page=page, page_size=page_size)


@router.get("/analyses/{analysis_id}", response_model=SystemThinkingReportSchema, summary="Get System Thinking report")
def get_analysis(
    analysis_id: str,
    service: SystemThinkingService = Depends(get_system_thinking_service),
):
    try:
        return service.get_report(analysis_id)
    except SystemThinkingError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.post("/variables/extract", response_model=list[SystemVariableSchema], summary="Extract conceptual variables")
def extract_variables(
    payload: VariableExtractRequest,
    service: SystemThinkingService = Depends(get_system_thinking_service),
) -> list[SystemVariableSchema]:
    return service.extract_variables(payload)


@router.get(
    "/analyses/{analysis_id}/variables",
    response_model=PaginatedVariablesResponse,
    summary="List system variables for an analysis",
)
def list_variables(
    analysis_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    service: SystemThinkingService = Depends(get_system_thinking_service),
):
    try:
        return service.list_variables(analysis_id, page=page, page_size=page_size)
    except SystemThinkingError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/relationships",
    response_model=PaginatedRelationshipsResponse,
    summary="List causal relationships for an analysis",
)
def list_relationships(
    analysis_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    service: SystemThinkingService = Depends(get_system_thinking_service),
):
    try:
        return service.list_relationships(analysis_id, page=page, page_size=page_size)
    except SystemThinkingError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.post("/loops/detect", response_model=list[FeedbackLoopSchema], summary="Detect and classify feedback loops")
def detect_loops(
    payload: LoopDetectRequest,
    service: SystemThinkingService = Depends(get_system_thinking_service),
):
    try:
        return service.detect_loops(payload)
    except SystemThinkingError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/loops",
    response_model=PaginatedLoopsResponse,
    summary="List detected feedback loops",
)
def list_loops(
    analysis_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    service: SystemThinkingService = Depends(get_system_thinking_service),
):
    try:
        return service.list_loops(analysis_id, page=page, page_size=page_size)
    except SystemThinkingError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/diagram",
    response_model=CytoscapeDiagramResponse,
    summary="Get Cytoscape.js Causal Loop Diagram payload",
)
def get_diagram(
    analysis_id: str,
    service: SystemThinkingService = Depends(get_system_thinking_service),
):
    try:
        return service.get_diagram(analysis_id)
    except SystemThinkingError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.patch(
    "/variables/{variable_id}/review",
    response_model=SystemValidationSchema,
    summary="Expert review of a system variable",
)
def review_variable(
    variable_id: str,
    payload: VariableReviewRequest,
    service: SystemThinkingService = Depends(get_system_thinking_service),
):
    try:
        return service.review_variable(variable_id, payload)
    except SystemThinkingError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.patch(
    "/relationships/{relationship_id}/review",
    response_model=SystemValidationSchema,
    summary="Expert review of a causal relationship",
)
def review_relationship(
    relationship_id: str,
    payload: RelationshipReviewRequest,
    service: SystemThinkingService = Depends(get_system_thinking_service),
):
    try:
        return service.review_relationship(relationship_id, payload)
    except SystemThinkingError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.patch(
    "/loops/{loop_id}/review",
    response_model=SystemValidationSchema,
    summary="Expert review of a feedback loop",
)
def review_loop(
    loop_id: str,
    payload: LoopReviewRequest,
    service: SystemThinkingService = Depends(get_system_thinking_service),
):
    try:
        return service.review_loop(loop_id, payload)
    except SystemThinkingError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.post(
    "/analyses/{analysis_id}/versions",
    response_model=SystemModelVersionSchema,
    summary="Create a new immutable model version snapshot",
)
def create_version(
    analysis_id: str,
    payload: ModelVersionCreateRequest,
    service: SystemThinkingService = Depends(get_system_thinking_service),
):
    try:
        return service.create_version(analysis_id, payload)
    except SystemThinkingError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)
