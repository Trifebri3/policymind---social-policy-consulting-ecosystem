"""Claim Extraction & Review API endpoints (Sprint 3E)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.schemas.nlp.claim import (
    ClaimExtractRequest,
    ClaimReviewRequest,
    ClaimSchema,
    PaginatedClaimsResponse,
)
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.evidence_link import ClaimExtractResponse
from app.services.claim_extraction.pipeline import (
    ClaimExtractionPipeline,
    ClaimPipelineError,
)

router = APIRouter(prefix="/claims", tags=["Claims"])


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


@router.post(
    "/extract",
    response_model=ClaimExtractResponse,
    summary="Extract atomic claims and link source evidence",
)
def extract_claims(
    payload: ClaimExtractRequest,
    pipeline: ClaimExtractionPipeline = Depends(get_claim_pipeline),
):
    """Run idempotent claim extraction and evidence linking for a document or text."""
    try:
        return pipeline.extract(payload)
    except ClaimPipelineError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "",
    response_model=PaginatedClaimsResponse,
    summary="List candidate claims with pagination and filters",
)
def list_claims(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    document_id: str | None = Query(default=None),
    claim_type: str | None = Query(default=None),
    review_status: str | None = Query(default=None),
    verification_status: str | None = Query(default=None),
    pipeline: ClaimExtractionPipeline = Depends(get_claim_pipeline),
) -> PaginatedClaimsResponse:
    """Return paginated candidate claims."""
    return pipeline.list_claims(
        page=page,
        page_size=page_size,
        document_id=document_id,
        claim_type=claim_type,
        review_status=review_status,
        verification_status=verification_status,
    )


@router.get(
    "/{claim_id}",
    response_model=ClaimSchema,
    summary="Get single candidate claim details",
)
def get_claim(
    claim_id: str,
    pipeline: ClaimExtractionPipeline = Depends(get_claim_pipeline),
):
    """Retrieve a single candidate claim by claim_id."""
    try:
        return pipeline.get_claim(claim_id)
    except ClaimPipelineError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.patch(
    "/{claim_id}/review",
    response_model=ClaimSchema,
    summary="Review, approve, edit, or reject a candidate claim",
)
def review_claim(
    claim_id: str,
    payload: ClaimReviewRequest,
    pipeline: ClaimExtractionPipeline = Depends(get_claim_pipeline),
):
    """Update claim review_status without automatically promoting verification_status."""
    try:
        return pipeline.review_claim(claim_id, payload)
    except ClaimPipelineError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)
