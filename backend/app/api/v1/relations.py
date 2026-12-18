"""Relation Extraction API endpoints (Sprint 3D)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.nlp.relations import RelationService, RelationServiceError
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.relation import (
    ExtractedRelationSchema,
    PaginatedRelationsResponse,
    RelationReviewRequest,
    RelationTypeRegistryResponse,
)
from app.schemas.nlp.relation_result import RelationExtractRequest, RelationExtractionResult

router = APIRouter(prefix="/relations", tags=["Relations"])


def get_relation_service(
    request: Request,
    db: Session = Depends(get_db),
) -> RelationService:
    """Provide RelationService wired with app settings and DB session."""
    settings: Settings = request.app.state.settings
    return RelationService(settings=settings, db=db)


def _error_response(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.get(
    "/types",
    response_model=RelationTypeRegistryResponse,
    summary="List registered semantic relation types",
)
def list_relation_types(
    service: RelationService = Depends(get_relation_service),
) -> RelationTypeRegistryResponse:
    """Return the centralized POLICYMIND relation taxonomy."""
    return service.get_relation_types()


@router.post(
    "/extract",
    response_model=RelationExtractionResult,
    summary="Extract semantic relations from text and NER entities",
)
def extract_relations(
    payload: RelationExtractRequest,
    service: RelationService = Depends(get_relation_service),
):
    """Extract modality- and negation-aware relations with full evidence provenance."""
    try:
        return service.extract_relations(payload)
    except RelationServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "",
    response_model=PaginatedRelationsResponse,
    summary="List extracted relations with pagination and filters",
)
def list_relations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    document_id: str | None = Query(default=None),
    predicate: str | None = Query(default=None),
    causal_status: str | None = Query(default=None),
    validation_status: str | None = Query(default=None),
    language: str | None = Query(default=None),
    service: RelationService = Depends(get_relation_service),
) -> PaginatedRelationsResponse:
    """Return paginated extracted relations."""
    return service.list_relations(
        page=page,
        page_size=page_size,
        document_id=document_id,
        predicate=predicate,
        causal_status=causal_status,
        validation_status=validation_status,
        language=language,
    )


@router.get(
    "/{relation_id}",
    response_model=ExtractedRelationSchema,
    summary="Get single relation details and evidence provenance",
)
def get_relation(
    relation_id: str,
    service: RelationService = Depends(get_relation_service),
):
    """Retrieve a single extracted relation by relation_id."""
    try:
        return service.get_relation(relation_id)
    except RelationServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.patch(
    "/{relation_id}/review",
    response_model=ExtractedRelationSchema,
    summary="Review and update relation validation or causal status",
)
def review_relation(
    relation_id: str,
    payload: RelationReviewRequest,
    service: RelationService = Depends(get_relation_service),
):
    """Update relation validation_status (blocked in production until RBAC auth is configured)."""
    try:
        return service.review_relation(relation_id, payload)
    except RelationServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)
