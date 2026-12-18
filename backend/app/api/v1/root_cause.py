"""Root Cause Analysis Engine API endpoints (Sprint 5A)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.db.neo4j import Neo4jManager
from app.infrastructure.neo4j.neo4j_client import Neo4jGraphClient
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.root_cause import (
    AlternativeExplanationSchema,
    CandidateReviewRequest,
    EvidenceGapSchema,
    ExpertReviewSchema,
    PaginatedAnalysesResponse,
    PaginatedCandidatesResponse,
    RootCauseAnalyzeRequest,
    RootCauseReportSchema,
)
from app.services.graph.graph_repository import Neo4jGraphRepository
from app.services.root_cause.issue_resolver import RootCauseError
from app.services.root_cause.root_cause_service import RootCauseService

router = APIRouter(prefix="/root-cause", tags=["Root Cause Analysis"])


def get_root_cause_service(
    request: Request,
    db: Session = Depends(get_db),
) -> RootCauseService:
    settings: Settings = request.app.state.settings
    graph_repo = getattr(request.app.state, "graph_repo", None)
    if graph_repo is None:
        neo4j_mgr: Neo4jManager = request.app.state.neo4j
        graph_repo = Neo4jGraphRepository(Neo4jGraphClient(neo4j_mgr.driver))
    return RootCauseService(settings=settings, db=db, graph_repo=graph_repo)


def _error_response(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.post("/analyze", response_model=RootCauseReportSchema, summary="Run evidence-grounded Root Cause Analysis")
def analyze_root_cause(
    payload: RootCauseAnalyzeRequest,
    service: RootCauseService = Depends(get_root_cause_service),
):
    try:
        return service.analyze(payload)
    except RootCauseError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get("/analyses", response_model=PaginatedAnalysesResponse, summary="List Root Cause Analysis sessions")
def list_analyses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: RootCauseService = Depends(get_root_cause_service),
) -> PaginatedAnalysesResponse:
    return service.list_analyses(page=page, page_size=page_size)


@router.get("/analyses/{analysis_id}", response_model=RootCauseReportSchema, summary="Get analysis details")
def get_analysis(
    analysis_id: str,
    service: RootCauseService = Depends(get_root_cause_service),
):
    try:
        return service.get_report(analysis_id)
    except RootCauseError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/candidates",
    response_model=PaginatedCandidatesResponse,
    summary="List ranked root-cause candidates",
)
def list_candidates(
    analysis_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: RootCauseService = Depends(get_root_cause_service),
):
    try:
        return service.list_candidates(analysis_id, page=page, page_size=page_size)
    except RootCauseError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/evidence-gaps",
    response_model=list[EvidenceGapSchema],
    summary="List identified evidence gaps",
)
def list_evidence_gaps(
    analysis_id: str,
    service: RootCauseService = Depends(get_root_cause_service),
):
    try:
        return service.list_evidence_gaps(analysis_id)
    except RootCauseError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/alternatives",
    response_model=list[AlternativeExplanationSchema],
    summary="List competing alternative explanations",
)
def list_alternatives(
    analysis_id: str,
    service: RootCauseService = Depends(get_root_cause_service),
):
    try:
        return service.list_alternatives(analysis_id)
    except RootCauseError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/report",
    response_model=RootCauseReportSchema,
    summary="Get full auditable Root Cause Analysis report",
)
def get_report(
    analysis_id: str,
    service: RootCauseService = Depends(get_root_cause_service),
):
    try:
        return service.get_report(analysis_id)
    except RootCauseError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.patch(
    "/candidates/{candidate_id}/review",
    response_model=ExpertReviewSchema,
    summary="Expert review decision on a root-cause candidate",
)
def review_candidate(
    candidate_id: str,
    payload: CandidateReviewRequest,
    service: RootCauseService = Depends(get_root_cause_service),
):
    try:
        return service.review_candidate(candidate_id, payload)
    except RootCauseError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)
