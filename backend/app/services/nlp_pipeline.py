"""Document Intelligence pipeline service orchestrating ingestion, extraction, preprocessing, and storage."""

import math
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.logging import get_logger
from app.db.models import DocumentChunkRecord, DocumentRecord
from app.nlp.extraction import get_extractor
from app.nlp.ingestion import (
    DocumentIngestionError,
    IngestedDocument,
    compute_sha256,
    extract_document_metadata,
    ingest_bytes,
    ingest_plain_text,
)
from app.nlp.preprocessing import SemanticChunker, detect_language, normalize_segments
from app.schemas.nlp.document import (
    DocumentChunkSchema,
    DocumentDetail,
    DocumentProcessRequest,
    DocumentSummary,
    DocumentUploadResponse,
    ExtractedSegment,
    PaginatedChunksResponse,
    PaginatedDocumentsResponse,
    SourceProvenance,
)

logger = get_logger("policymind.services.nlp_pipeline")


class DocumentNotFoundError(Exception):
    """Raised when a requested document_id does not exist."""

    def __init__(self, document_id: str) -> None:
        super().__init__(f"Document '{document_id}' not found.")
        self.document_id = document_id


def _record_to_chunk_schema(record: DocumentChunkRecord) -> DocumentChunkSchema:
    return DocumentChunkSchema(
        chunk_id=record.chunk_id,
        document_id=record.document_id,
        chunk_index=record.chunk_index,
        text=record.text,
        original_text=record.original_text,
        token_count_approx=record.token_count_approx,
        tokenizer=record.tokenizer,
        page=record.page,
        pages=list(record.pages_json or []),
        section=record.section,
        sections=list(record.sections_json or []),
        start_offset=record.start_offset,
        end_offset=record.end_offset,
        language=record.language,
        language_confidence=record.language_confidence,
        source_type=record.source_type,
        validation_status=record.validation_status,
        source_provenance=SourceProvenance(**record.provenance_json),
    )


def _record_to_summary(record: DocumentRecord, chunk_count: int) -> DocumentSummary:
    return DocumentSummary(
        document_id=record.document_id,
        filename=record.filename,
        file_type=record.file_type,
        mime_type=record.mime_type,
        file_size_bytes=record.file_size_bytes,
        sha256=record.sha256,
        language=record.language,
        language_confidence=record.language_confidence,
        source_type=record.source_type,
        validation_status=record.validation_status,
        extraction_status=record.extraction_status,
        chunk_count=chunk_count,
        page_count=record.page_count,
        ocr_required_pages=list(record.ocr_required_pages or []),
        extraction_warnings=list(record.extraction_warnings or []),
        created_at=record.created_at,
    )


def _record_to_detail(record: DocumentRecord) -> DocumentDetail:
    chunks = [_record_to_chunk_schema(c) for c in record.chunks]
    segments = [ExtractedSegment(**seg) for seg in (record.segments_json or [])]
    return DocumentDetail(
        document_id=record.document_id,
        filename=record.filename,
        file_type=record.file_type,
        mime_type=record.mime_type,
        file_size_bytes=record.file_size_bytes,
        sha256=record.sha256,
        language=record.language,
        language_confidence=record.language_confidence,
        source_type=record.source_type,
        validation_status=record.validation_status,
        extraction_status=record.extraction_status,
        chunk_count=len(chunks),
        page_count=record.page_count,
        ocr_required_pages=list(record.ocr_required_pages or []),
        extraction_warnings=list(record.extraction_warnings or []),
        created_at=record.created_at,
        metadata=dict(record.metadata_json or {}),
        original_text=record.original_text,
        normalized_text=record.normalized_text,
        segments=segments,
        chunks=chunks,
    )


class DocumentIntelligenceService:
    """Service coordinating Sprint 3A document ingestion, extraction, preprocessing, and retrieval."""

    def __init__(self, settings: Settings, db: Session) -> None:
        self._settings = settings
        self._db = db
        self._chunker = SemanticChunker(
            min_tokens=settings.chunk_min_tokens,
            target_tokens=settings.chunk_target_tokens,
            max_tokens=settings.chunk_max_tokens,
            overlap_ratio=settings.chunk_overlap_ratio,
        )

    def _find_by_sha256(self, sha256: str) -> DocumentRecord | None:
        stmt = select(DocumentRecord).where(DocumentRecord.sha256 == sha256)
        return self._db.execute(stmt).scalar_one_or_none()

    def process_upload(
        self,
        content: bytes,
        filename: str | None = None,
        declared_mime_type: str | None = None,
    ) -> DocumentUploadResponse:
        """Ingest, deduplicate, extract, normalize, chunk, and persist an uploaded file."""
        if content:
            existing = self._find_by_sha256(compute_sha256(content))
            if existing is not None:
                logger.info("Duplicate upload detected for sha256=%s (doc=%s)", existing.sha256, existing.document_id)
                return DocumentUploadResponse(
                    document=_record_to_detail(existing),
                    is_duplicate=True,
                    message="Duplicate document detected via SHA-256; returning existing processed record.",
                )

        ingested = ingest_bytes(
            content=content,
            filename=filename,
            declared_mime_type=declared_mime_type,
            max_size_bytes=self._settings.max_upload_size_bytes,
        )
        return self._run_pipeline_and_persist(ingested)

    def process_plain_text(self, payload: DocumentProcessRequest) -> DocumentUploadResponse:
        """Ingest, deduplicate, normalize, chunk, and persist plain text submitted via API."""
        encoded = payload.text.encode("utf-8")
        if payload.text.strip():
            existing = self._find_by_sha256(compute_sha256(encoded))
            if existing is not None:
                logger.info("Duplicate text submission detected (doc=%s)", existing.document_id)
                return DocumentUploadResponse(
                    document=_record_to_detail(existing),
                    is_duplicate=True,
                    message="Duplicate document content detected via SHA-256; returning existing processed record.",
                )

        ingested = ingest_plain_text(
            text=payload.text,
            title=payload.title or payload.source_name,
            max_size_bytes=self._settings.max_upload_size_bytes,
        )
        extra_meta = dict(payload.metadata or {})
        if payload.title:
            extra_meta.setdefault("title", payload.title)
        if payload.source_name:
            extra_meta.setdefault("source_name", payload.source_name)
        return self._run_pipeline_and_persist(ingested, extra_metadata=extra_meta)

    def _run_pipeline_and_persist(
        self,
        ingested: IngestedDocument,
        extra_metadata: dict[str, Any] | None = None,
    ) -> DocumentUploadResponse:
        metadata = extract_document_metadata(ingested)
        if extra_metadata:
            metadata.update(extra_metadata)

        extractor = get_extractor(ingested.file_type)
        extraction = extractor.extract(ingested)

        norm_result, per_segment_norm = normalize_segments(extraction.segments)
        lang_result = detect_language(
            norm_result.normalized_text,
            min_confidence=self._settings.language_min_confidence,
            min_chars=self._settings.language_min_chars,
        )

        chunks = self._chunker.chunk(
            doc=ingested,
            segments=extraction.segments,
            per_segment_normalized=per_segment_norm,
            full_normalized_text=norm_result.normalized_text,
            language_result=lang_result,
        )

        if norm_result.normalization_notes:
            metadata["normalization_notes"] = norm_result.normalization_notes
        if norm_result.removed_headers_footers:
            metadata["removed_headers_footers"] = norm_result.removed_headers_footers

        record = DocumentRecord(
            document_id=ingested.document_id,
            filename=ingested.original_filename,
            file_type=ingested.file_type,
            mime_type=ingested.mime_type,
            file_size_bytes=ingested.file_size_bytes,
            sha256=ingested.sha256,
            language=lang_result.language,
            language_confidence=lang_result.confidence,
            source_type=ingested.source_type,
            validation_status=ingested.validation_status,
            extraction_status=extraction.extraction_status,
            page_count=extraction.page_count,
            ocr_required_pages=extraction.ocr_required_pages,
            extraction_warnings=extraction.warnings,
            metadata_json=metadata,
            segments_json=[seg.model_dump() for seg in extraction.segments],
            original_text=norm_result.original_text,
            normalized_text=norm_result.normalized_text,
            created_at=ingested.ingested_at,
        )

        for chunk in chunks:
            record.chunks.append(
                DocumentChunkRecord(
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    chunk_index=chunk.chunk_index,
                    text=chunk.text,
                    original_text=chunk.original_text,
                    token_count_approx=chunk.token_count_approx,
                    tokenizer=chunk.tokenizer,
                    page=chunk.page,
                    pages_json=chunk.pages,
                    section=chunk.section,
                    sections_json=chunk.sections,
                    start_offset=chunk.start_offset,
                    end_offset=chunk.end_offset,
                    language=chunk.language,
                    language_confidence=chunk.language_confidence,
                    source_type=chunk.source_type,
                    validation_status=chunk.validation_status,
                    provenance_json=chunk.source_provenance.model_dump(mode="json"),
                )
            )

        self._db.add(record)
        self._db.commit()
        self._db.refresh(record)

        logger.info(
            "Processed document %s (type=%s, lang=%s, chunks=%d, status=%s)",
            record.document_id,
            record.file_type,
            record.language,
            len(chunks),
            record.extraction_status,
        )

        return DocumentUploadResponse(
            document=_record_to_detail(record),
            is_duplicate=False,
            message="Document ingested and processed successfully.",
        )

    def list_documents(self, page: int = 1, page_size: int = 20) -> PaginatedDocumentsResponse:
        """Return a paginated list of ingested documents."""
        total = self._db.execute(select(func.count(DocumentRecord.id))).scalar_one()
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 0

        stmt = (
            select(DocumentRecord)
            .order_by(DocumentRecord.created_at.desc(), DocumentRecord.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        records = self._db.execute(stmt).scalars().all()
        items = [_record_to_summary(rec, len(rec.chunks)) for rec in records]
        return PaginatedDocumentsResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_document(self, document_id: str) -> DocumentDetail:
        """Retrieve full details for a single document."""
        stmt = select(DocumentRecord).where(DocumentRecord.document_id == document_id)
        record = self._db.execute(stmt).scalar_one_or_none()
        if record is None:
            raise DocumentNotFoundError(document_id)
        return _record_to_detail(record)

    def get_document_chunks(
        self,
        document_id: str,
        page: int = 1,
        page_size: int = 50,
    ) -> PaginatedChunksResponse:
        """Retrieve paginated chunks for a specific document."""
        doc_exists = self._db.execute(
            select(DocumentRecord.id).where(DocumentRecord.document_id == document_id)
        ).scalar_one_or_none()
        if doc_exists is None:
            raise DocumentNotFoundError(document_id)

        total = self._db.execute(
            select(func.count(DocumentChunkRecord.id)).where(
                DocumentChunkRecord.document_id == document_id
            )
        ).scalar_one()
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 0

        stmt = (
            select(DocumentChunkRecord)
            .where(DocumentChunkRecord.document_id == document_id)
            .order_by(DocumentChunkRecord.chunk_index.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        records = self._db.execute(stmt).scalars().all()
        items = [_record_to_chunk_schema(rec) for rec in records]
        return PaginatedChunksResponse(
            document_id=document_id,
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )
