"""Entity Resolution API endpoints (Sprint 4A)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.entity_resolution import (
    EntityResolutionCandidateSchema,
    EntityResolutionReviewRequest,
    EntityResolveRequest,
    EntityResolveResponse,
    PaginatedResolutionCandidatesResponse,
)
from app.services.entity_resolution.resolution_service import (
    EntityResolutionError,
    EntityResolutionService,
)

router = APIRouter(prefix="/entities", tags=["Entity Resolution"])


def get_resolution_service(
    request: Request,
    db: Session = Depends(get_db),
) -> EntityResolutionService:
    settings: Settings = request.app.state.settings
    return EntityResolutionService(settings=settings, db=db)


def _error_response(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.post("/resolve", response_model=EntityResolveResponse, summary="Run entity resolution across NER entities")
def resolve_entities(
    payload: EntityResolveRequest,
    service: EntityResolutionService = Depends(get_resolution_service),
) -> EntityResolveResponse:
    return service.resolve(payload)


@router.get(
    "/resolution-candidates",
    response_model=PaginatedResolutionCandidatesResponse,
    summary="List entity resolution candidates",
)
def list_resolution_candidates(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    resolution_status: str | None = Query(default=None),
    service: EntityResolutionService = Depends(get_resolution_service),
) -> PaginatedResolutionCandidatesResponse:
    return service.list_candidates(page=page, page_size=page_size, resolution_status=resolution_status)


@router.patch(
    "/resolution-candidates/{resolution_id}/review",
    response_model=EntityResolutionCandidateSchema,
    summary="Approve merge or reject an entity resolution candidate",
)
def review_resolution_candidate(
    resolution_id: str,
    payload: EntityResolutionReviewRequest,
    service: EntityResolutionService = Depends(get_resolution_service),
):
    try:
        return service.review_candidate(resolution_id, payload)
    except EntityResolutionError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)
