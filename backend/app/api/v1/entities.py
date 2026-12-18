"""Named Entity Recognition (NER) API endpoints (Sprint 3C)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.nlp.ner import EntityService, EntityServiceError
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.entity import (
    EntityRecordSchema,
    EntityReviewRequest,
    EntityTypeRegistryResponse,
    PaginatedEntitiesResponse,
)
from app.schemas.nlp.ner_result import EntityExtractRequest, NerExtractionResult

router = APIRouter(prefix="/entities", tags=["Entities"])


def get_entity_service(
    request: Request,
    db: Session = Depends(get_db),
) -> EntityService:
    """Provide EntityService wired with app settings and DB session."""
    settings: Settings = request.app.state.settings
    return EntityService(settings=settings, db=db)


def _error_response(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.get(
    "/types",
    response_model=EntityTypeRegistryResponse,
    summary="List registered NER entity categories",
)
def list_entity_types(
    service: EntityService = Depends(get_entity_service),
) -> EntityTypeRegistryResponse:
    """Return the centralized 14-category POLICYMIND entity registry."""
    return service.get_entity_types()


@router.post(
    "/extract",
    response_model=NerExtractionResult,
    summary="Extract development entities from text",
)
def extract_entities(
    payload: EntityExtractRequest,
    service: EntityService = Depends(get_entity_service),
):
    """Extract entities with exact character offsets, provenance, and resolution candidates."""
    try:
        return service.extract_entities(payload)
    except EntityServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "",
    response_model=PaginatedEntitiesResponse,
    summary="List extracted entities with pagination and filters",
)
def list_entities(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    document_id: str | None = Query(default=None),
    entity_type: str | None = Query(default=None),
    validation_status: str | None = Query(default=None),
    language: str | None = Query(default=None),
    service: EntityService = Depends(get_entity_service),
) -> PaginatedEntitiesResponse:
    """Return paginated extracted entities."""
    return service.list_entities(
        page=page,
        page_size=page_size,
        document_id=document_id,
        entity_type=entity_type,
        validation_status=validation_status,
        language=language,
    )


@router.get(
    "/{entity_id}",
    response_model=EntityRecordSchema,
    summary="Get single entity details and provenance",
)
def get_entity(
    entity_id: str,
    service: EntityService = Depends(get_entity_service),
):
    """Retrieve a single extracted entity by entity_id."""
    try:
        return service.get_entity(entity_id)
    except EntityServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.patch(
    "/{entity_id}/review",
    response_model=EntityRecordSchema,
    summary="Review and update entity validation status",
)
def review_entity(
    entity_id: str,
    payload: EntityReviewRequest,
    service: EntityService = Depends(get_entity_service),
):
    """Update entity validation_status (blocked in production until RBAC auth is configured)."""
    try:
        return service.review_entity(entity_id, payload)
    except EntityServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)
