"""Document Intelligence API endpoints (Sprint 3A)."""

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.nlp.ingestion import DocumentIngestionError
from app.schemas.nlp.document import (
    DocumentDetail,
    DocumentProcessRequest,
    DocumentUploadResponse,
    ErrorResponse,
    PaginatedChunksResponse,
    PaginatedDocumentsResponse,
)
from app.services.nlp_pipeline import DocumentIntelligenceService, DocumentNotFoundError

router = APIRouter(prefix="/documents", tags=["Documents"])


def get_document_service(
    request: Request,
    db: Session = Depends(get_db),
) -> DocumentIntelligenceService:
    """Provide DocumentIntelligenceService wired with app settings and DB session."""
    settings: Settings = request.app.state.settings
    return DocumentIntelligenceService(settings=settings, db=db)


def _error_response(status_code: int, error_code: str, detail: str) -> JSONResponse:
    payload = ErrorResponse(error_code=error_code, detail=detail)
    return JSONResponse(status_code=status_code, content=payload.model_dump())


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    summary="Upload and process a document file",
)
async def upload_document(
    file: UploadFile = File(...),
    service: DocumentIntelligenceService = Depends(get_document_service),
):
    """Upload a supported document (PDF, DOCX, TXT, CSV, XLSX, HTML, JSON)."""
    try:
        content = await file.read()
        return service.process_upload(
            content=content,
            filename=file.filename,
            declared_mime_type=file.content_type,
        )
    except DocumentIngestionError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.post(
    "/process",
    response_model=DocumentUploadResponse,
    summary="Process plain text submitted via API",
)
def process_text_document(
    payload: DocumentProcessRequest,
    service: DocumentIntelligenceService = Depends(get_document_service),
):
    """Ingest, normalize, detect language, and chunk plain text content."""
    try:
        return service.process_plain_text(payload)
    except DocumentIngestionError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "",
    response_model=PaginatedDocumentsResponse,
    summary="List ingested documents",
)
def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: DocumentIntelligenceService = Depends(get_document_service),
) -> PaginatedDocumentsResponse:
    """Return paginated document summaries."""
    return service.list_documents(page=page, page_size=page_size)


@router.get(
    "/{document_id}",
    response_model=DocumentDetail,
    summary="Get document details and provenance",
)
def get_document(
    document_id: str,
    service: DocumentIntelligenceService = Depends(get_document_service),
):
    """Return full document details including original/normalized text and chunks."""
    try:
        return service.get_document(document_id)
    except DocumentNotFoundError as exc:
        return _error_response(404, "DOCUMENT_NOT_FOUND", str(exc))


@router.get(
    "/{document_id}/chunks",
    response_model=PaginatedChunksResponse,
    summary="Get paginated chunks for a document",
)
def get_document_chunks(
    document_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    service: DocumentIntelligenceService = Depends(get_document_service),
):
    """Return paginated provenance-preserving chunks for a document."""
    try:
        return service.get_document_chunks(document_id, page=page, page_size=page_size)
    except DocumentNotFoundError as exc:
        return _error_response(404, "DOCUMENT_NOT_FOUND", str(exc))
