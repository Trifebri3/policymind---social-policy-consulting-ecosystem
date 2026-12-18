"""Program Registry API endpoints (Sprint 7A)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.db.neo4j import Neo4jManager
from app.infrastructure.neo4j.neo4j_client import Neo4jGraphClient
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.programs import (
    PaginatedProgramsResponse,
    ProgramCreateRequest,
    ProgramImportRequest,
    ProgramImportResponse,
    ProgramReviewRequest,
    ProgramReviewSchema,
    ProgramSchema,
    ProgramUpdateRequest,
)
from app.services.graph.graph_repository import Neo4jGraphRepository
from app.services.programs.program_service import ProgramError, ProgramService

router = APIRouter(prefix="/programs", tags=["Program Registry"])


def get_program_service(
    request: Request,
    db: Session = Depends(get_db),
) -> ProgramService:
    settings: Settings = request.app.state.settings
    graph_repo = getattr(request.app.state, "graph_repo", None)
    if graph_repo is None:
        neo4j_mgr: Neo4jManager = request.app.state.neo4j
        graph_repo = Neo4jGraphRepository(Neo4jGraphClient(neo4j_mgr.driver))
    return ProgramService(settings=settings, db=db, graph_repo=graph_repo)


def _err(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.get("/categories", summary="List supported program categories")
def list_categories(service: ProgramService = Depends(get_program_service)) -> list[dict[str, str]]:
    return service.list_categories()


@router.post("", response_model=ProgramSchema, summary="Register a development program")
def create_program(
    payload: ProgramCreateRequest,
    service: ProgramService = Depends(get_program_service),
) -> ProgramSchema:
    return service.create_program(payload)


@router.get("", response_model=PaginatedProgramsResponse, summary="List registered programs")
def list_programs(
    program_type: str | None = Query(default=None),
    program_status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: ProgramService = Depends(get_program_service),
) -> PaginatedProgramsResponse:
    return service.list_programs(
        program_type=program_type,
        program_status=program_status,
        page=page,
        page_size=page_size,
    )


@router.post("/import", response_model=ProgramImportResponse, summary="Batch import programs from JSON or CSV")
def import_programs(
    payload: ProgramImportRequest,
    service: ProgramService = Depends(get_program_service),
) -> ProgramImportResponse:
    return service.import_batch(payload)


@router.get("/{program_id}", response_model=ProgramSchema, summary="Get program details")
def get_program(program_id: str, service: ProgramService = Depends(get_program_service)):
    try:
        return service.get_program(program_id)
    except ProgramError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.patch("/{program_id}", response_model=ProgramSchema, summary="Update program fields")
def update_program(
    program_id: str,
    payload: ProgramUpdateRequest,
    service: ProgramService = Depends(get_program_service),
):
    try:
        return service.update_program(program_id, payload)
    except ProgramError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post("/{program_id}/extract", response_model=ProgramSchema, summary="Extract structured fields from program text")
def extract_program(program_id: str, service: ProgramService = Depends(get_program_service)):
    try:
        return service.extract_program(program_id)
    except ProgramError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.patch("/{program_id}/review", response_model=ProgramReviewSchema, summary="Review a program record")
def review_program(
    program_id: str,
    payload: ProgramReviewRequest,
    service: ProgramService = Depends(get_program_service),
):
    try:
        return service.review_program(program_id, payload)
    except ProgramError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)
