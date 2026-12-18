"""Repository for EvidenceRecord and ClaimEvidenceLinkRecord."""

from datetime import UTC, datetime
import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import ClaimEvidenceLinkRecord, EvidenceRecord
from app.schemas.nlp.evidence_link import (
    ClaimEvidenceLinkSchema,
    EvidenceLinkReviewRequest,
    PaginatedEvidenceLinksResponse,
)


def link_record_to_schema(rec: ClaimEvidenceLinkRecord) -> ClaimEvidenceLinkSchema:
    return ClaimEvidenceLinkSchema(
        link_id=rec.link_id,
        claim_id=rec.claim_id,
        evidence_id=rec.evidence_id,
        document_id=rec.document_id,
        chunk_id=rec.chunk_id,
        quote_text=rec.quote_text,
        relationship_type=rec.relationship_type,  # type: ignore[arg-type]
        explanation=rec.explanation,
        evidence_start_offset=rec.evidence_start_offset,
        evidence_end_offset=rec.evidence_end_offset,
        extraction_method=rec.extraction_method,
        algorithm_version=rec.algorithm_version,
        validation_status=rec.validation_status,
        review_status=rec.review_status,  # type: ignore[arg-type]
        reviewer_id=rec.reviewer_id,
        reviewer_note=rec.reviewer_note,
        reviewed_at=rec.reviewed_at,
        created_at=rec.created_at,
    )


class EvidenceLinkRepository:
    """Data-access layer for EvidenceRecord and ClaimEvidenceLinkRecord."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_or_create_evidence(self, evidence: EvidenceRecord) -> EvidenceRecord:
        existing = self._db.execute(
            select(EvidenceRecord).where(EvidenceRecord.quote_hash == evidence.quote_hash)
        ).scalar_one_or_none()
        if existing is not None:
            return existing
        self._db.add(evidence)
        self._db.flush()
        return evidence

    def create_link_idempotent(
        self,
        link: ClaimEvidenceLinkRecord,
    ) -> tuple[ClaimEvidenceLinkRecord, bool]:
        existing = self._db.execute(
            select(ClaimEvidenceLinkRecord).where(
                ClaimEvidenceLinkRecord.claim_id == link.claim_id,
                ClaimEvidenceLinkRecord.evidence_id == link.evidence_id,
                ClaimEvidenceLinkRecord.relationship_type == link.relationship_type,
            )
        ).scalar_one_or_none()
        if existing is not None:
            return existing, False
        self._db.add(link)
        self._db.flush()
        return link, True

    def get_link_by_id(self, link_id: str) -> ClaimEvidenceLinkRecord | None:
        return self._db.execute(
            select(ClaimEvidenceLinkRecord).where(ClaimEvidenceLinkRecord.link_id == link_id)
        ).scalar_one_or_none()

    def list_links(
        self,
        page: int = 1,
        page_size: int = 20,
        document_id: str | None = None,
        claim_id: str | None = None,
        relationship_type: str | None = None,
        review_status: str | None = None,
    ) -> PaginatedEvidenceLinksResponse:
        filters = []
        if document_id:
            filters.append(ClaimEvidenceLinkRecord.document_id == document_id)
        if claim_id:
            filters.append(ClaimEvidenceLinkRecord.claim_id == claim_id)
        if relationship_type:
            filters.append(ClaimEvidenceLinkRecord.relationship_type == relationship_type.strip().lower())
        if review_status:
            filters.append(ClaimEvidenceLinkRecord.review_status == review_status.strip().lower())

        count_stmt = select(func.count(ClaimEvidenceLinkRecord.id))
        if filters:
            count_stmt = count_stmt.where(*filters)
        total = self._db.execute(count_stmt).scalar_one()
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 0

        stmt = select(ClaimEvidenceLinkRecord)
        if filters:
            stmt = stmt.where(*filters)
        stmt = (
            stmt.order_by(ClaimEvidenceLinkRecord.created_at.desc(), ClaimEvidenceLinkRecord.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = self._db.execute(stmt).scalars().all()
        return PaginatedEvidenceLinksResponse(
            items=[link_record_to_schema(r) for r in rows],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def apply_review(
        self,
        record: ClaimEvidenceLinkRecord,
        payload: EvidenceLinkReviewRequest,
    ) -> ClaimEvidenceLinkRecord:
        record.review_status = payload.review_status
        record.reviewer_id = payload.reviewer_id
        record.reviewer_note = payload.reviewer_note
        record.reviewed_at = datetime.now(UTC)
        if payload.relationship_type is not None:
            record.relationship_type = payload.relationship_type
        if payload.explanation is not None:
            record.explanation = payload.explanation
        self._db.flush()
        return record
