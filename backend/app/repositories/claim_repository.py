"""Repository for ClaimRecord persistence, idempotent insertion, and review updates."""

from datetime import UTC, datetime
import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import ClaimRecord
from app.schemas.nlp.claim import ClaimReviewRequest, ClaimSchema, PaginatedClaimsResponse


def claim_record_to_schema(rec: ClaimRecord) -> ClaimSchema:
    return ClaimSchema(
        claim_id=rec.claim_id,
        document_id=rec.document_id,
        chunk_id=rec.chunk_id,
        sentence_id=rec.sentence_id,
        claim_text=rec.claim_text,
        normalized_claim=rec.normalized_claim,
        subject=rec.subject,
        predicate=rec.predicate,
        object=rec.object,
        claim_type=rec.claim_type,  # type: ignore[arg-type]
        modality=rec.modality,  # type: ignore[arg-type]
        polarity=rec.polarity,  # type: ignore[arg-type]
        temporal_scope=rec.temporal_scope,
        geographic_scope=rec.geographic_scope,
        qualifiers=list(rec.qualifiers_json or []),
        entity_refs=list(rec.entity_refs_json or []),
        extraction_method=rec.extraction_method,
        algorithm_version=rec.algorithm_version,
        extraction_status=rec.extraction_status,  # type: ignore[arg-type]
        review_status=rec.review_status,  # type: ignore[arg-type]
        verification_status=rec.verification_status,  # type: ignore[arg-type]
        source_type=rec.source_type,
        reviewer_id=rec.reviewer_id,
        reviewer_note=rec.reviewer_note,
        reviewed_at=rec.reviewed_at,
        created_at=rec.created_at,
        updated_at=rec.updated_at,
    )


class ClaimRepository:
    """Data-access layer for ClaimRecord."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_claim_id(self, claim_id: str) -> ClaimRecord | None:
        return self._db.execute(
            select(ClaimRecord).where(ClaimRecord.claim_id == claim_id)
        ).scalar_one_or_none()

    def get_by_hash(self, claim_hash: str) -> ClaimRecord | None:
        return self._db.execute(
            select(ClaimRecord).where(ClaimRecord.claim_hash == claim_hash)
        ).scalar_one_or_none()

    def upsert_idempotent(self, record: ClaimRecord) -> tuple[ClaimRecord, bool]:
        """Insert a claim if its claim_hash does not exist; return (record, created)."""
        existing = self.get_by_hash(record.claim_hash)
        if existing is not None:
            return existing, False
        self._db.add(record)
        self._db.flush()
        return record, True

    def list_claims(
        self,
        page: int = 1,
        page_size: int = 20,
        document_id: str | None = None,
        claim_type: str | None = None,
        review_status: str | None = None,
        verification_status: str | None = None,
    ) -> PaginatedClaimsResponse:
        filters = []
        if document_id:
            filters.append(ClaimRecord.document_id == document_id)
        if claim_type:
            filters.append(ClaimRecord.claim_type == claim_type.strip().lower())
        if review_status:
            filters.append(ClaimRecord.review_status == review_status.strip().lower())
        if verification_status:
            filters.append(ClaimRecord.verification_status == verification_status.strip().lower())

        count_stmt = select(func.count(ClaimRecord.id))
        if filters:
            count_stmt = count_stmt.where(*filters)
        total = self._db.execute(count_stmt).scalar_one()
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 0

        stmt = select(ClaimRecord)
        if filters:
            stmt = stmt.where(*filters)
        stmt = (
            stmt.order_by(ClaimRecord.created_at.desc(), ClaimRecord.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = self._db.execute(stmt).scalars().all()
        return PaginatedClaimsResponse(
            items=[claim_record_to_schema(r) for r in rows],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def apply_review(self, record: ClaimRecord, payload: ClaimReviewRequest) -> ClaimRecord:
        record.review_status = payload.review_status
        record.reviewer_id = payload.reviewer_id
        record.reviewer_note = payload.reviewer_note
        record.reviewed_at = datetime.now(UTC)

        if payload.review_status == "edited":
            if payload.normalized_claim is not None:
                record.normalized_claim = payload.normalized_claim
            if payload.claim_type is not None:
                record.claim_type = payload.claim_type
            if payload.modality is not None:
                record.modality = payload.modality
            if payload.polarity is not None:
                record.polarity = payload.polarity
            if payload.subject is not None:
                record.subject = payload.subject
            if payload.predicate is not None:
                record.predicate = payload.predicate
            if payload.object is not None:
                record.object = payload.object

        self._db.flush()
        return record
