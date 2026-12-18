"""Repository for authoritative relational EmbeddingRecord metadata."""

from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import EmbeddingRecord
from app.schemas.nlp.embedding import EmbeddingRecordSchema


def embedding_record_to_schema(rec: EmbeddingRecord) -> EmbeddingRecordSchema:
    return EmbeddingRecordSchema(
        embedding_id=rec.embedding_id,
        record_id=rec.record_id,
        content_type=rec.content_type,
        document_id=rec.document_id,
        chunk_id=rec.chunk_id,
        original_text=rec.original_text,
        language=rec.language,
        domain=rec.domain,
        source_type=rec.source_type,
        validation_status=rec.validation_status,
        model_id=rec.model_id,
        model_version=rec.model_version,
        embedding_dimension=rec.embedding_dimension,
        vector_status=rec.vector_status,
        provenance=dict(rec.provenance_json or {}),
        created_at=rec.created_at,
    )


class EmbeddingRepository:
    """Data-access layer for EmbeddingRecord."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_idempotency_key(self, key: str) -> EmbeddingRecord | None:
        return self._db.execute(
            select(EmbeddingRecord).where(EmbeddingRecord.idempotency_key == key)
        ).scalar_one_or_none()

    def upsert_idempotent(self, record: EmbeddingRecord) -> tuple[EmbeddingRecord, bool]:
        existing = self.get_by_idempotency_key(record.idempotency_key)
        if existing is not None:
            return existing, False
        self._db.add(record)
        self._db.flush()
        return record, True

    def list_all(self) -> list[EmbeddingRecord]:
        return list(
            self._db.execute(select(EmbeddingRecord).order_by(EmbeddingRecord.id.asc())).scalars().all()
        )

    def list_filtered(
        self,
        content_types: list[str] | None = None,
        languages: list[str] | None = None,
        domains: list[str] | None = None,
        validation_statuses: list[str] | None = None,
        source_types: list[str] | None = None,
        document_id: str | None = None,
    ) -> list[EmbeddingRecord]:
        stmt = select(EmbeddingRecord)
        if content_types:
            stmt = stmt.where(EmbeddingRecord.content_type.in_(content_types))
        if languages:
            stmt = stmt.where(EmbeddingRecord.language.in_(languages))
        if domains:
            stmt = stmt.where(EmbeddingRecord.domain.in_(domains))
        if validation_statuses:
            stmt = stmt.where(EmbeddingRecord.validation_status.in_(validation_statuses))
        if source_types:
            stmt = stmt.where(EmbeddingRecord.source_type.in_(source_types))
        if document_id:
            stmt = stmt.where(EmbeddingRecord.document_id == document_id)
        return list(self._db.execute(stmt).scalars().all())

    def get_statistics(self) -> dict[str, object]:
        rows = self.list_all()
        by_type = Counter(r.content_type for r in rows)
        by_status = Counter(r.validation_status for r in rows)
        return {
            "total": len(rows),
            "by_content_type": dict(by_type),
            "by_validation_status": dict(by_status),
        }
