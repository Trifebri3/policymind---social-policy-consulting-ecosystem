"""SDG & National Policy Alignment API endpoints (Sprint 6A)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.db.neo4j import Neo4jManager
from app.infrastructure.neo4j.neo4j_client import Neo4jGraphClient
from app.schemas.nlp.alignment import (
    AlignmentAnalyzeRequest,
    AlignmentCandidateReviewRequest,
    AlignmentCandidateSchema,
    AlignmentReportSchema,
    ExpertAlignmentReviewSchema,
    PaginatedAlignmentAnalysesResponse,
    PolicyConflictSchema,
    PolicyGapSchema,
)
from app.schemas.nlp.document import ErrorResponse
from app.services.alignment.alignment_service import AlignmentService
from app.services.alignment.context_resolver import AlignmentError
from app.services.graph.graph_repository import Neo4jGraphRepository
from app.services.root_cause.issue_resolver import RootCauseError

router = APIRouter(prefix="/alignment", tags=["SDG & Policy Alignment"])


def get_alignment_service(
    request: Request,
    db: Session = Depends(get_db),
) -> AlignmentService:
    settings: Settings = request.app.state.settings
    graph_repo = getattr(request.app.state, "graph_repo", None)
    if graph_repo is None:
        neo4j_mgr: Neo4jManager = request.app.state.neo4j
        graph_repo = Neo4jGraphRepository(Neo4jGraphClient(neo4j_mgr.driver))
    return AlignmentService(settings=settings, db=db, graph_repo=graph_repo)


def _err(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.post("/analyze", response_model=AlignmentReportSchema, summary="Run SDG & Policy Alignment analysis")
def analyze_alignment(
    payload: AlignmentAnalyzeRequest,
    service: AlignmentService = Depends(get_alignment_service),
):
    try:
        return service.analyze(payload)
    except (AlignmentError, RootCauseError) as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/analyses", response_model=PaginatedAlignmentAnalysesResponse, summary="List alignment analyses")
def list_analyses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: AlignmentService = Depends(get_alignment_service),
) -> PaginatedAlignmentAnalysesResponse:
    return service.list_analyses(page=page, page_size=page_size)


@router.get("/analyses/{analysis_id}", response_model=AlignmentReportSchema, summary="Get alignment analysis details")
def get_analysis(analysis_id: str, service: AlignmentService = Depends(get_alignment_service)):
    try:
        return service.get_report(analysis_id)
    except AlignmentError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/sdg",
    response_model=list[AlignmentCandidateSchema],
    summary="List SDG alignment results",
)
def list_sdg_alignments(analysis_id: str, service: AlignmentService = Depends(get_alignment_service)):
    try:
        return service.list_sdg_alignments(analysis_id)
    except AlignmentError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/policies",
    response_model=list[AlignmentCandidateSchema],
    summary="List Policy alignment results",
)
def list_policy_alignments(analysis_id: str, service: AlignmentService = Depends(get_alignment_service)):
    try:
        return service.list_policy_alignments(analysis_id)
    except AlignmentError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/gaps",
    response_model=list[PolicyGapSchema],
    summary="List policy coverage gaps",
)
def list_gaps(analysis_id: str, service: AlignmentService = Depends(get_alignment_service)):
    try:
        return service.list_gaps(analysis_id)
    except AlignmentError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/conflicts",
    response_model=list[PolicyConflictSchema],
    summary="List potential policy conflicts and overlaps",
)
def list_conflicts(analysis_id: str, service: AlignmentService = Depends(get_alignment_service)):
    try:
        return service.list_conflicts(analysis_id)
    except AlignmentError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/report",
    response_model=AlignmentReportSchema,
    summary="Get full auditable Alignment Report",
)
def get_report(analysis_id: str, service: AlignmentService = Depends(get_alignment_service)):
    try:
        return service.get_report(analysis_id)
    except AlignmentError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.patch(
    "/candidates/{candidate_id}/review",
    response_model=ExpertAlignmentReviewSchema,
    summary="Expert review decision on an alignment candidate",
)
def review_candidate(
    candidate_id: str,
    payload: AlignmentCandidateReviewRequest,
    service: AlignmentService = Depends(get_alignment_service),
):
    try:
        return service.review_candidate(candidate_id, payload)
    except AlignmentError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)
