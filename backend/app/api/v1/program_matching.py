"""Program Matching & Coverage Analysis API endpoints (Sprint 7A)."""

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from app.api.v1.programs import _err, get_program_service
from app.schemas.nlp.programs import (
    PaginatedProgramMatchAnalysesResponse,
    ProgramCompareRequest,
    ProgramComparisonResponse,
    ProgramCoverageGapSchema,
    ProgramIntelligenceReportSchema,
    ProgramMatchAnalyzeRequest,
    ProgramMatchCandidateSchema,
    ProgramOverlapSchema,
    ProgramReviewRequest,
    ProgramReviewSchema,
)
from app.services.programs.program_service import ProgramError, ProgramService
from app.services.root_cause.issue_resolver import RootCauseError

router = APIRouter(prefix="/program-matching", tags=["Program Matching"])


@router.post("/analyze", response_model=ProgramIntelligenceReportSchema, summary="Run Program Matching & Coverage analysis")
def analyze_matching(
    payload: ProgramMatchAnalyzeRequest,
    service: ProgramService = Depends(get_program_service),
):
    try:
        return service.analyze_matching(payload)
    except (ProgramError, RootCauseError) as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/analyses", response_model=PaginatedProgramMatchAnalysesResponse, summary="List program matching analyses")
def list_analyses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: ProgramService = Depends(get_program_service),
) -> PaginatedProgramMatchAnalysesResponse:
    return service.list_match_analyses(page=page, page_size=page_size)


@router.get("/analyses/{analysis_id}", response_model=ProgramIntelligenceReportSchema, summary="Get matching analysis details")
def get_analysis(analysis_id: str, service: ProgramService = Depends(get_program_service)):
    try:
        return service.get_match_report(analysis_id)
    except ProgramError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/matches",
    response_model=list[ProgramMatchCandidateSchema],
    summary="List matched program candidates",
)
def list_matches(analysis_id: str, service: ProgramService = Depends(get_program_service)):
    try:
        return service.list_matches(analysis_id)
    except ProgramError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/gaps",
    response_model=list[ProgramCoverageGapSchema],
    summary="List program coverage gaps",
)
def list_gaps(analysis_id: str, service: ProgramService = Depends(get_program_service)):
    try:
        return service.list_gaps(analysis_id)
    except ProgramError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/overlaps",
    response_model=list[ProgramOverlapSchema],
    summary="List program overlaps and complementarity",
)
def list_overlaps(analysis_id: str, service: ProgramService = Depends(get_program_service)):
    try:
        return service.list_overlaps(analysis_id)
    except ProgramError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post("/compare", response_model=ProgramComparisonResponse, summary="Compare matched programs")
def compare_programs(
    payload: ProgramCompareRequest,
    service: ProgramService = Depends(get_program_service),
):
    try:
        return service.compare_programs(payload)
    except ProgramError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.patch(
    "/candidates/{candidate_id}/review",
    response_model=ProgramReviewSchema,
    summary="Review a program match candidate",
)
def review_candidate(
    candidate_id: str,
    payload: ProgramReviewRequest,
    service: ProgramService = Depends(get_program_service),
):
    try:
        return service.review_match_candidate(candidate_id, payload)
    except ProgramError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{analysis_id}/report",
    response_model=ProgramIntelligenceReportSchema,
    summary="Get full Program Intelligence Report",
)
def get_report(analysis_id: str, service: ProgramService = Depends(get_program_service)):
    try:
        return service.get_match_report(analysis_id)
    except ProgramError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)
