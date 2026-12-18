"""Service layer for NER extraction, persistence, entity resolution, and review."""

import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import EntityRecord
from app.nlp.ner.entity_extractor import EntityExtractor
from app.nlp.ner.entity_registry import EntityRegistry, get_default_entity_registry
from app.nlp.ner.entity_resolver import find_resolution_candidates
from app.schemas.nlp.entity import (
    EntityRecordSchema,
    EntityReviewRequest,
    EntityTypeRegistryResponse,
    PaginatedEntitiesResponse,
)
from app.schemas.nlp.ner_result import EntityExtractRequest, NerExtractionResult


class EntityServiceError(Exception):
    """Structured error raised by EntityService."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


def _record_to_schema(rec: EntityRecord) -> EntityRecordSchema:
    return EntityRecordSchema(
        entity_id=rec.entity_id,
        document_id=rec.document_id,
        chunk_id=rec.chunk_id,
        text=rec.text,
        normalized_name=rec.normalized_name,
        entity_type=rec.entity_type,
        start_offset=rec.start_offset,
        end_offset=rec.end_offset,
        offset_text_type=rec.offset_text_type,  # type: ignore[arg-type]
        language=rec.language,
        extraction_method=rec.extraction_method,
        confidence=rec.confidence,
        validation_status=rec.validation_status,  # type: ignore[arg-type]
        source_type=rec.source_type,
        dictionary_version=rec.dictionary_version,
        rule_id=rec.rule_id,
        reviewer_note=rec.reviewer_note,
        created_at=rec.created_at,
    )


class EntityService:
    """Coordinates NER extraction, DB persistence, candidate resolution, and review."""

    def __init__(
        self,
        settings: Settings,
        db: Session,
        registry: EntityRegistry | None = None,
    ) -> None:
        self._settings = settings
        self._db = db
        self._registry = registry or get_default_entity_registry()
        self._extractor = EntityExtractor(registry=self._registry)

    def get_entity_types(self) -> EntityTypeRegistryResponse:
        return self._registry.to_response()

    def extract_entities(self, request: EntityExtractRequest) -> NerExtractionResult:
        if not request.text or not request.text.strip():
            raise EntityServiceError("EMPTY_TEXT", "Input text cannot be empty or whitespace-only.", 400)

        try:
            result = self._extractor.extract(
                text=request.text,
                document_id=request.document_id,
                chunk_id=request.chunk_id,
                language=request.language,
                use_normalized_text=request.use_normalized_text,
            )
        except ValueError as exc:
            raise EntityServiceError("INVALID_NER_INPUT", str(exc), 400) from exc

        # Retrieve existing entities for cross-document resolution candidate matching
        existing_rows = self._db.execute(select(EntityRecord).limit(500)).scalars().all()
        existing_schemas = [_record_to_schema(r) for r in existing_rows]
        if existing_schemas and result.entities:
            result.resolution_candidates = find_resolution_candidates(result.entities, existing_schemas)

        if request.persist and result.entities:
            for ent in result.entities:
                self._db.add(
                    EntityRecord(
                        entity_id=ent.entity_id,
                        document_id=ent.document_id,
                        chunk_id=ent.chunk_id,
                        text=ent.text,
                        normalized_name=ent.normalized_name,
                        entity_type=ent.entity_type,
                        start_offset=ent.start_offset,
                        end_offset=ent.end_offset,
                        offset_text_type=ent.offset_text_type,
                        language=ent.language,
                        extraction_method=ent.extraction_method,
                        confidence=ent.confidence,
                        validation_status="unvalidated",
                        source_type="extracted",
                        dictionary_version=ent.dictionary_version,
                        rule_id=ent.rule_id,
                        created_at=ent.created_at,
                    )
                )
            self._db.commit()

        return result

    def list_entities(
        self,
        page: int = 1,
        page_size: int = 20,
        document_id: str | None = None,
        entity_type: str | None = None,
        validation_status: str | None = None,
        language: str | None = None,
    ) -> PaginatedEntitiesResponse:
        filters = []
        if document_id:
            filters.append(EntityRecord.document_id == document_id)
        if entity_type:
            filters.append(EntityRecord.entity_type == entity_type.strip().upper())
        if validation_status:
            filters.append(EntityRecord.validation_status == validation_status.strip().lower())
        if language:
            filters.append(EntityRecord.language == language.strip().lower())

        count_stmt = select(func.count(EntityRecord.id))
        if filters:
            count_stmt = count_stmt.where(*filters)
        total = self._db.execute(count_stmt).scalar_one()
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 0

        stmt = select(EntityRecord)
        if filters:
            stmt = stmt.where(*filters)
        stmt = (
            stmt.order_by(EntityRecord.created_at.desc(), EntityRecord.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = self._db.execute(stmt).scalars().all()
        return PaginatedEntitiesResponse(
            items=[_record_to_schema(r) for r in rows],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_entity(self, entity_id: str) -> EntityRecordSchema:
        row = self._db.execute(
            select(EntityRecord).where(EntityRecord.entity_id == entity_id)
        ).scalar_one_or_none()
        if row is None:
            raise EntityServiceError("ENTITY_NOT_FOUND", f"Entity '{entity_id}' not found.", 404)
        return _record_to_schema(row)

    def review_entity(self, entity_id: str, payload: EntityReviewRequest) -> EntityRecordSchema:
        # Guard against unrestricted production review until RBAC/auth is implemented
        if self._settings.app_env == "production":
            raise EntityServiceError(
                "AUTHORIZATION_REQUIRED",
                "Entity review is disabled in production until authentication/RBAC is configured.",
                status_code=403,
            )

        row = self._db.execute(
            select(EntityRecord).where(EntityRecord.entity_id == entity_id)
        ).scalar_one_or_none()
        if row is None:
            raise EntityServiceError("ENTITY_NOT_FOUND", f"Entity '{entity_id}' not found.", 404)

        row.validation_status = payload.validation_status
        row.reviewer_note = payload.reviewer_note
        self._db.commit()
        self._db.refresh(row)
        return _record_to_schema(row)
