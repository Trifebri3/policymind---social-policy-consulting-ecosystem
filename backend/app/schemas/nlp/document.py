"""Pydantic schemas for Sprint 3A Document Intelligence Engine."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

SourceType = Literal["uploaded_document"]
ValidationStatus = Literal["unvalidated", "reviewed", "verified"]
ExtractionStatus = Literal["extracted", "empty", "requires_ocr", "partial", "failed"]


class SourceProvenance(BaseModel):
    """Provenance metadata linking extracted text or chunks back to the source document."""

    document_id: str
    original_filename: str | None = None
    file_type: str
    mime_type: str
    sha256: str
    source_type: str = Field(default="uploaded_document")
    validation_status: str = Field(default="unvalidated")
    extraction_method: str
    source_location: str
    page: int | None = None
    section: str | None = None
    sheet: str | None = None
    row: int | None = None
    json_path: str | None = None
    ingested_at: datetime


class ExtractedSegment(BaseModel):
    """Single extracted text unit with structural reference and extraction status."""

    document_id: str
    segment_index: int
    text: str
    page: int | None = None
    section: str | None = None
    sheet: str | None = None
    row: int | None = None
    json_path: str | None = None
    extraction_method: str
    source_location: str
    extraction_status: ExtractionStatus
    warning: str | None = None


class LanguageDetectionResult(BaseModel):
    """Result of language detection with confidence and reliability flag."""

    language: str
    confidence: float | None = None
    method: str
    is_reliable: bool = False


class NormalizedTextResult(BaseModel):
    """Result of text normalization preserving both original and normalized text."""

    original_text: str
    normalized_text: str
    removed_headers_footers: list[str] = Field(default_factory=list)
    normalization_notes: list[str] = Field(default_factory=list)


class DocumentChunkSchema(BaseModel):
    """Provenance-preserving semantic chunk ready for downstream NLP."""

    chunk_id: str
    document_id: str
    chunk_index: int
    text: str
    original_text: str
    token_count_approx: int
    tokenizer: str
    page: int | None = None
    pages: list[int] = Field(default_factory=list)
    section: str | None = None
    sections: list[str] = Field(default_factory=list)
    start_offset: int | None = None
    end_offset: int | None = None
    language: str
    language_confidence: float | None = None
    source_type: str = Field(default="uploaded_document")
    validation_status: str = Field(default="unvalidated")
    source_provenance: SourceProvenance


class DocumentSummary(BaseModel):
    """Summary view of an ingested document for list endpoints."""

    document_id: str
    filename: str | None = None
    file_type: str
    mime_type: str
    file_size_bytes: int
    sha256: str
    language: str
    language_confidence: float | None = None
    source_type: str = Field(default="uploaded_document")
    validation_status: str = Field(default="unvalidated")
    extraction_status: str
    chunk_count: int
    page_count: int | None = None
    ocr_required_pages: list[int] = Field(default_factory=list)
    extraction_warnings: list[str] = Field(default_factory=list)
    created_at: datetime


class DocumentDetail(DocumentSummary):
    """Detailed view of an ingested document including normalized text and metadata."""

    metadata: dict[str, Any] = Field(default_factory=dict)
    original_text: str
    normalized_text: str
    segments: list[ExtractedSegment] = Field(default_factory=list)
    chunks: list[DocumentChunkSchema] = Field(default_factory=list)


class DocumentProcessRequest(BaseModel):
    """Request payload for processing plain text submitted via API."""

    text: str = Field(..., min_length=1, description="Plain text content to process")
    title: str | None = Field(default=None, max_length=255)
    source_name: str | None = Field(default=None, max_length=255)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentUploadResponse(BaseModel):
    """Response returned after uploading or processing a document."""

    document: DocumentDetail
    is_duplicate: bool = False
    message: str


class PaginatedDocumentsResponse(BaseModel):
    """Paginated list of ingested documents."""

    items: list[DocumentSummary]
    total: int
    page: int
    page_size: int
    total_pages: int


class PaginatedChunksResponse(BaseModel):
    """Paginated list of chunks for a specific document."""

    document_id: str
    items: list[DocumentChunkSchema]
    total: int
    page: int
    page_size: int
    total_pages: int


class ErrorResponse(BaseModel):
    """Structured API error response."""

    error_code: str
    detail: str
    context: dict[str, Any] = Field(default_factory=dict)
