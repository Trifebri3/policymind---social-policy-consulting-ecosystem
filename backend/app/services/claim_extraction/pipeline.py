"""Transactional, idempotent Claim & Evidence Extraction pipeline."""

from dataclasses import dataclass
import hashlib
from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import ClaimRecord, DocumentChunkRecord, DocumentRecord
from app.nlp.preprocessing.language_detector import detect_language
from app.nlp.preprocessing.normalizer import normalize_text
from app.repositories.claim_repository import ClaimRepository, claim_record_to_schema
from app.repositories.evidence_link_repository import (
    EvidenceLinkRepository,
    link_record_to_schema,
)
from app.schemas.nlp.claim import (
    ClaimExtractRequest,
    ClaimReviewRequest,
    ClaimSchema,
    PaginatedClaimsResponse,
)
from app.schemas.nlp.evidence_link import (
    ClaimEvidenceLinkSchema,
    ClaimExtractResponse,
    EvidenceLinkReviewRequest,
    PaginatedEvidenceLinksResponse,
)
from app.services.claim_extraction.atomic_segmenter import segment_atomic_claims
from app.services.claim_extraction.attribute_extractor import extract_claim_attributes
from app.services.claim_extraction.candidate_detector import detect_candidate_sentences
from app.services.claim_extraction.claim_classifier import (
    CLAIM_CLASSIFIER_VERSION,
    classify_claim_type,
)
from app.services.evidence.evidence_identifier import identify_evidence_span
from app.services.evidence.evidence_linker import EvidenceLinker


class ClaimPipelineError(Exception):
    """Structured error raised by ClaimExtractionPipeline."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


@dataclass
class _ChunkInput:
    chunk_id: str
    text: str
    page_number: int | None
    section: str | None
    language: str
    source_type: str
    metadata: dict[str, Any]


class ClaimExtractionPipeline:
    """Orchestrates candidate claim detection, segmentation, classification, and evidence linking."""

    def __init__(self, settings: Settings, db: Session) -> None:
        self._settings = settings
        self._db = db
        self._claim_repo = ClaimRepository(db)
        self._link_repo = EvidenceLinkRepository(db)
        self._linker = EvidenceLinker(self._link_repo)

    def _resolve_chunks(self, request: ClaimExtractRequest) -> list[_ChunkInput]:
        if request.text is not None:
            if not request.text.strip():
                raise ClaimPipelineError("EMPTY_TEXT", "Submitted text cannot be empty.", 400)
            chunk_id = request.chunk_ids[0] if request.chunk_ids else f"{request.document_id}-CH-ADHOC"
            lang = request.language or detect_language(request.text).language
            return [
                _ChunkInput(
                    chunk_id=chunk_id,
                    text=request.text,
                    page_number=None,
                    section=None,
                    language=lang,
                    source_type=request.source_type,
                    metadata={},
                )
            ]

        doc = self._db.execute(
            select(DocumentRecord).where(DocumentRecord.document_id == request.document_id)
        ).scalar_one_or_none()
        if doc is None:
            raise ClaimPipelineError(
                "DOCUMENT_NOT_FOUND",
                f"Document '{request.document_id}' not found.",
                status_code=404,
            )

        stmt = select(DocumentChunkRecord).where(DocumentChunkRecord.document_id == request.document_id)
        if request.chunk_ids:
            stmt = stmt.where(DocumentChunkRecord.chunk_id.in_(request.chunk_ids))
        stmt = stmt.order_by(DocumentChunkRecord.chunk_index.asc())
        rows = self._db.execute(stmt).scalars().all()
        if not rows:
            raise ClaimPipelineError(
                "CHUNKS_NOT_FOUND",
                f"No matching chunks found for document '{request.document_id}'.",
                status_code=404,
            )

        return [
            _ChunkInput(
                chunk_id=c.chunk_id,
                text=c.text,
                page_number=c.page,
                section=c.section,
                language=request.language or c.language,
                source_type=doc.source_type,
                metadata=dict(doc.metadata_json or {}),
            )
            for c in rows
        ]

    def extract(self, request: ClaimExtractRequest) -> ClaimExtractResponse:
        chunks = self._resolve_chunks(request)
        claims_out: list[ClaimSchema] = []
        links_out: list[ClaimEvidenceLinkSchema] = []
        warnings: list[str] = []
        new_claims_count = 0
        new_links_count = 0

        try:
            for chunk in chunks:
                candidates = detect_candidate_sentences(
                    text=chunk.text,
                    document_id=request.document_id,
                    chunk_id=chunk.chunk_id,
                )
                for cand in candidates:
                    atomic_segments = segment_atomic_claims(
                        cand,
                        split_compound=request.options.extract_atomic_claims,
                    )
                    for seg in atomic_segments:
                        norm_claim = normalize_text(seg.claim_text)
                        claim_hash = hashlib.sha256(
                            f"{request.document_id}|{chunk.chunk_id}|{norm_claim.lower()}".encode("utf-8")
                        ).hexdigest()

                        claim_type = classify_claim_type(seg.claim_text)
                        if request.options.extract_attributes:
                            attrs = extract_claim_attributes(
                                claim_text=seg.claim_text,
                                document_id=request.document_id,
                                chunk_id=chunk.chunk_id,
                                language=chunk.language,
                            )
                        else:
                            attrs = None

                        record = ClaimRecord(
                            claim_id=f"CLM-{uuid.uuid4().hex[:12].upper()}",
                            document_id=request.document_id,
                            chunk_id=chunk.chunk_id,
                            sentence_id=seg.sentence_id,
                            claim_hash=claim_hash,
                            claim_text=seg.claim_text,
                            normalized_claim=norm_claim,
                            subject=attrs.subject if attrs else None,
                            predicate=attrs.predicate if attrs else None,
                            object=attrs.object if attrs else None,
                            claim_type=claim_type,
                            modality=attrs.modality if attrs else "asserted",
                            polarity=attrs.polarity if attrs else "positive",
                            temporal_scope=attrs.temporal_scope if attrs else None,
                            geographic_scope=attrs.geographic_scope if attrs else None,
                            qualifiers_json=attrs.qualifiers if attrs else [],
                            entity_refs_json=attrs.entity_refs if attrs else [],
                            extraction_method="rule_based",
                            algorithm_version=f"claim_pipeline-{CLAIM_CLASSIFIER_VERSION}",
                            extraction_status="extracted",
                            review_status="pending_review",
                            verification_status="unverified",
                            source_type=chunk.source_type,
                        )
                        persisted_claim, created_claim = self._claim_repo.upsert_idempotent(record)
                        if created_claim:
                            new_claims_count += 1
                        claims_out.append(claim_record_to_schema(persisted_claim))

                        if request.options.link_evidence:
                            ev = identify_evidence_span(
                                document_id=request.document_id,
                                chunk_id=chunk.chunk_id,
                                quote_text=cand.text,
                                start_offset=cand.start_offset,
                                end_offset=cand.end_offset,
                                page_number=chunk.page_number,
                                section=chunk.section,
                                source_type=chunk.source_type,
                                document_metadata=chunk.metadata,
                                has_geographic_scope=bool(persisted_claim.geographic_scope),
                            )
                            link_rec, created_link = self._linker.link(
                                claim_id=persisted_claim.claim_id,
                                claim_text=persisted_claim.claim_text,
                                claim_polarity=persisted_claim.polarity,
                                evidence=ev,
                                source_text=chunk.text,
                            )
                            if link_rec is not None:
                                if created_link:
                                    new_links_count += 1
                                links_out.append(link_record_to_schema(link_rec))

            self._db.commit()
        except ClaimPipelineError:
            self._db.rollback()
            raise
        except Exception as exc:
            self._db.rollback()
            raise ClaimPipelineError("EXTRACTION_FAILED", f"Claim extraction failed: {exc}", 500) from exc

        if not claims_out:
            warnings.append("No informative candidate claims detected in the provided input.")

        return ClaimExtractResponse(
            document_id=request.document_id,
            claims_extracted=len(claims_out),
            evidence_links_created=new_links_count,
            validation_status="unvalidated",
            verification_status="unverified",
            claims=claims_out,
            evidence_links=links_out,
            warnings=warnings,
        )

    def list_claims(
        self,
        page: int = 1,
        page_size: int = 20,
        document_id: str | None = None,
        claim_type: str | None = None,
        review_status: str | None = None,
        verification_status: str | None = None,
    ) -> PaginatedClaimsResponse:
        return self._claim_repo.list_claims(
            page=page,
            page_size=page_size,
            document_id=document_id,
            claim_type=claim_type,
            review_status=review_status,
            verification_status=verification_status,
        )

    def get_claim(self, claim_id: str) -> ClaimSchema:
        rec = self._claim_repo.get_by_claim_id(claim_id)
        if rec is None:
            raise ClaimPipelineError("CLAIM_NOT_FOUND", f"Claim '{claim_id}' not found.", 404)
        return claim_record_to_schema(rec)

    def review_claim(self, claim_id: str, payload: ClaimReviewRequest) -> ClaimSchema:
        if self._settings.app_env == "production":
            raise ClaimPipelineError(
                "AUTHORIZATION_REQUIRED",
                "Claim review is disabled in production until authentication/RBAC is configured.",
                status_code=403,
            )
        rec = self._claim_repo.get_by_claim_id(claim_id)
        if rec is None:
            raise ClaimPipelineError("CLAIM_NOT_FOUND", f"Claim '{claim_id}' not found.", 404)
        updated = self._claim_repo.apply_review(rec, payload)
        self._db.commit()
        self._db.refresh(updated)
        return claim_record_to_schema(updated)

    def list_evidence_links(
        self,
        page: int = 1,
        page_size: int = 20,
        document_id: str | None = None,
        claim_id: str | None = None,
        relationship_type: str | None = None,
        review_status: str | None = None,
    ) -> PaginatedEvidenceLinksResponse:
        return self._link_repo.list_links(
            page=page,
            page_size=page_size,
            document_id=document_id,
            claim_id=claim_id,
            relationship_type=relationship_type,
            review_status=review_status,
        )

    def get_evidence_link(self, link_id: str) -> ClaimEvidenceLinkSchema:
        rec = self._link_repo.get_link_by_id(link_id)
        if rec is None:
            raise ClaimPipelineError("EVIDENCE_LINK_NOT_FOUND", f"Evidence link '{link_id}' not found.", 404)
        return link_record_to_schema(rec)

    def review_evidence_link(
        self,
        link_id: str,
        payload: EvidenceLinkReviewRequest,
    ) -> ClaimEvidenceLinkSchema:
        if self._settings.app_env == "production":
            raise ClaimPipelineError(
                "AUTHORIZATION_REQUIRED",
                "Evidence link review is disabled in production until authentication/RBAC is configured.",
                status_code=403,
            )
        rec = self._link_repo.get_link_by_id(link_id)
        if rec is None:
            raise ClaimPipelineError("EVIDENCE_LINK_NOT_FOUND", f"Evidence link '{link_id}' not found.", 404)
        updated = self._link_repo.apply_review(rec, payload)
        self._db.commit()
        self._db.refresh(updated)
        return link_record_to_schema(updated)
