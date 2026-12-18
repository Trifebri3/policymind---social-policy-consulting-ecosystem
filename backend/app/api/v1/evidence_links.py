"""Claim-Evidence Link retrieval and review API endpoints (Sprint 3E)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.evidence_link import (
    ClaimEvidenceLinkSchema,
    EvidenceLinkReviewRequest,
    PaginatedEvidenceLinksResponse,
)
from app.services.claim_extraction.pipeline import (
    ClaimExtractionPipeline,
    ClaimPipelineError,
)

router = APIRouter(prefix="/evidence/links", tags=["Evidence Links"])


def get_claim_pipeline(
    request: Request,
    db: Session = Depends(get_db),
) -> ClaimExtractionPipeline:
    """Provide ClaimExtractionPipeline wired with app settings and DB session."""
    settings: Settings = request.app.state.settings
    return ClaimExtractionPipeline(settings=settings, db=db)


def _error_response(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.get(
    "",
    response_model=PaginatedEvidenceLinksResponse,
    summary="List claim-evidence links with pagination and filters",
)
def list_evidence_links(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    document_id: str | None = Query(default=None),
    claim_id: str | None = Query(default=None),
    relationship_type: str | None = Query(default=None),
    review_status: str | None = Query(default=None),
    pipeline: ClaimExtractionPipeline = Depends(get_claim_pipeline),
) -> PaginatedEvidenceLinksResponse:
    """Return paginated claim-evidence links."""
    return pipeline.list_evidence_links(
        page=page,
        page_size=page_size,
        document_id=document_id,
        claim_id=claim_id,
        relationship_type=relationship_type,
        review_status=review_status,
    )


@router.get(
    "/{link_id}",
    response_model=ClaimEvidenceLinkSchema,
    summary="Get single claim-evidence link details",
)
def get_evidence_link(
    link_id: str,
    pipeline: ClaimExtractionPipeline = Depends(get_claim_pipeline),
):
    """Retrieve a single claim-evidence link by link_id."""
    try:
        return pipeline.get_evidence_link(link_id)
    except ClaimPipelineError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.patch(
    "/{link_id}/review",
    response_model=ClaimEvidenceLinkSchema,
    summary="Review or update a claim-evidence link relationship",
)
def review_evidence_link(
    link_id: str,
    payload: EvidenceLinkReviewRequest,
    pipeline: ClaimExtractionPipeline = Depends(get_claim_pipeline),
):
    """Update claim-evidence link review_status or relationship_type."""
    try:
        return pipeline.review_evidence_link(link_id, payload)
    except ClaimPipelineError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)
