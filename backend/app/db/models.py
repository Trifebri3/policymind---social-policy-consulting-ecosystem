"""SQLAlchemy ORM models for POLICYMIND Document Intelligence."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class DocumentRecord(Base):
    """Persisted document record with governance, provenance, and extracted texts."""

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_type: Mapped[str] = mapped_column(String(32), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)

    language: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown")
    language_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    source_type: Mapped[str] = mapped_column(String(64), nullable=False, default="uploaded_document")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    extraction_status: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")

    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ocr_required_pages: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    extraction_warnings: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    segments_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)

    original_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    normalized_text: Mapped[str] = mapped_column(Text, nullable=False, default="")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    chunks: Mapped[list["DocumentChunkRecord"]] = relationship(
        "DocumentChunkRecord",
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="DocumentChunkRecord.chunk_index",
    )


class DocumentChunkRecord(Base):
    """Persisted provenance-preserving semantic chunk."""

    __tablename__ = "document_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chunk_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    document_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("documents.document_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    token_count_approx: Mapped[int] = mapped_column(Integer, nullable=False)
    tokenizer: Mapped[str] = mapped_column(String(64), nullable=False)

    page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pages_json: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    section: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sections_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    start_offset: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_offset: Mapped[int | None] = mapped_column(Integer, nullable=True)

    language: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown")
    language_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    source_type: Mapped[str] = mapped_column(String(64), nullable=False, default="uploaded_document")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    provenance_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    document: Mapped[DocumentRecord] = relationship("DocumentRecord", back_populates="chunks")


class EntityRecord(Base):
    """Persisted extracted entity with exact character offsets and governance status."""

    __tablename__ = "entities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    document_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    chunk_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(512), index=True, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)

    start_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    end_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    offset_text_type: Mapped[str] = mapped_column(String(32), nullable=False, default="original_text")

    language: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown")
    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")
    dictionary_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rule_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reviewer_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class RelationRecord(Base):
    """Persisted extracted semantic relation with evidence provenance and governance status."""

    __tablename__ = "relations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    relation_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    subject_entity_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    object_entity_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    subject_text: Mapped[str] = mapped_column(Text, nullable=False)
    object_text: Mapped[str] = mapped_column(Text, nullable=False)
    subject_type: Mapped[str] = mapped_column(String(64), nullable=False)
    object_type: Mapped[str] = mapped_column(String(64), nullable=False)
    predicate: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    normalized_predicate: Mapped[str] = mapped_column(String(64), nullable=False)

    document_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    chunk_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    sentence_id: Mapped[str] = mapped_column(String(64), nullable=False)

    evidence_text: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_start_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    evidence_end_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    subject_start_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    subject_end_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    object_start_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    object_end_offset: Mapped[int] = mapped_column(Integer, nullable=False)

    relation_trigger: Mapped[str] = mapped_column(String(128), nullable=False)
    modality: Mapped[str] = mapped_column(String(32), nullable=False, default="certain")
    modality_trigger: Mapped[str | None] = mapped_column(String(64), nullable=True)
    negation: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    polarity: Mapped[str] = mapped_column(String(32), nullable=False, default="positive")
    negation_trigger: Mapped[str | None] = mapped_column(String(64), nullable=True)
    causal_status: Mapped[str] = mapped_column(String(32), nullable=False, default="association")

    language: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown")
    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False, default="rule_based")
    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")
    reviewer_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ClaimRecord(Base):
    """Persisted candidate claim with structured attributes and separated governance statuses."""

    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    claim_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    document_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    chunk_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    sentence_id: Mapped[str] = mapped_column(String(64), nullable=False)
    claim_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)

    claim_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_claim: Mapped[str] = mapped_column(Text, nullable=False)
    subject: Mapped[str | None] = mapped_column(String(512), nullable=True)
    predicate: Mapped[str | None] = mapped_column(String(128), nullable=True)
    object: Mapped[str | None] = mapped_column(String(512), nullable=True)

    claim_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="descriptive")
    modality: Mapped[str] = mapped_column(String(32), nullable=False, default="asserted")
    polarity: Mapped[str] = mapped_column(String(32), nullable=False, default="positive")
    temporal_scope: Mapped[str | None] = mapped_column(String(255), nullable=True)
    geographic_scope: Mapped[str | None] = mapped_column(String(255), nullable=True)
    qualifiers_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    entity_refs_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False, default="rule_based")
    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)

    extraction_status: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")
    review_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="pending_review")
    verification_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="unverified")
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")

    reviewer_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reviewer_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)

    evidence_links: Mapped[list["ClaimEvidenceLinkRecord"]] = relationship(
        "ClaimEvidenceLinkRecord",
        back_populates="claim",
        cascade="all, delete-orphan",
    )


class EvidenceRecord(Base):
    """Persisted source evidence quotation with provenance and multi-dimensional quality metadata."""

    __tablename__ = "evidences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evidence_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    document_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    chunk_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    quote_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)

    quote_text: Mapped[str] = mapped_column(Text, nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section: Mapped[str | None] = mapped_column(String(255), nullable=True)
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    organization: Mapped[str | None] = mapped_column(String(255), nullable=True)
    publication_date: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    doi: Mapped[str | None] = mapped_column(String(128), nullable=True)
    methodology: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="uploaded_document")
    provenance_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    quality_metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    claim_links: Mapped[list["ClaimEvidenceLinkRecord"]] = relationship(
        "ClaimEvidenceLinkRecord",
        back_populates="evidence",
        cascade="all, delete-orphan",
    )


class ClaimEvidenceLinkRecord(Base):
    """Associative table linking claims to source evidence quotations and review status."""

    __tablename__ = "claim_evidence_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    link_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    claim_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("claims.claim_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    evidence_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("evidences.evidence_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    document_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    chunk_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    quote_text: Mapped[str] = mapped_column(Text, nullable=False)

    relationship_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_start_offset: Mapped[int] = mapped_column(Integer, nullable=False)
    evidence_end_offset: Mapped[int] = mapped_column(Integer, nullable=False)

    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False, default="rule_based")
    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    review_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="pending_review")

    reviewer_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reviewer_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    claim: Mapped[ClaimRecord] = relationship("ClaimRecord", back_populates="evidence_links")
    evidence: Mapped[EvidenceRecord] = relationship("EvidenceRecord", back_populates="claim_links")


class EmbeddingRecord(Base):
    """Authoritative relational metadata for generated vector embeddings."""

    __tablename__ = "embeddings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    embedding_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    record_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    content_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    document_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    chunk_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)

    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    embedding_input_text: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(16), index=True, nullable=False, default="unknown")
    domain: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)

    source_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="uploaded_document")
    validation_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="unvalidated")

    model_id: Mapped[str] = mapped_column(String(128), nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    embedding_dimension: Mapped[int] = mapped_column(Integer, nullable=False)
    vector_status: Mapped[str] = mapped_column(String(32), nullable=False, default="indexed")

    provenance_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class KnowledgeItemRecord(Base):
    """Authoritative Knowledge Base lifecycle record across the 4 knowledge layers."""

    __tablename__ = "knowledge_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    knowledge_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    source_record_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    item_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    canonical_name: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    domain: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)

    knowledge_layer: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="extracted_candidate")
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")
    extraction_status: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")
    review_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="pending_review")
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unverified")
    publication_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="draft")
    synchronization_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="not_synced")

    provenance_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    reviewer_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class KnowledgeAuditRecord(Base):
    """Immutable audit trail for knowledge review, publishing, merges, and synchronization."""

    __tablename__ = "knowledge_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    audit_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    aggregate_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    aggregate_type: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(128), nullable=False)
    previous_state: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    new_state: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class OutboxEventRecord(Base):
    """Transactional outbox event for reliable PostgreSQL -> Neo4j + Qdrant synchronization."""

    __tablename__ = "outbox_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    aggregate_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="pending")
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class EntityResolutionRecord(Base):
    """Persisted entity resolution candidate and human merge/reject decision."""

    __tablename__ = "entity_resolution_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    resolution_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    source_entity_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    target_entity_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    original_surface_form: Mapped[str] = mapped_column(String(512), nullable=False)
    target_surface_form: Mapped[str] = mapped_column(String(512), nullable=False)
    canonical_name: Mapped[str] = mapped_column(String(512), nullable=False)
    aliases_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    entity_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    matching_method: Mapped[str] = mapped_column(String(32), nullable=False)
    matching_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    resolution_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="pending_review")
    requires_human_approval: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    reviewer_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reviewer_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class RootCauseAnalysisRecord(Base):
    """Authoritative Root Cause Analysis session record (Sprint 5A)."""

    __tablename__ = "root_cause_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    analysis_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    issue_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    issue_query: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_issue_name: Mapped[str] = mapped_column(String(512), nullable=False)
    location_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    geographic_scope: Mapped[str | None] = mapped_column(String(255), nullable=True)
    domain_filters_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    time_period_start: Mapped[str | None] = mapped_column(String(32), nullable=True)
    time_period_end: Mapped[str | None] = mapped_column(String(32), nullable=True)

    analysis_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="completed")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    publication_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unpublished")

    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)
    configuration_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    graph_snapshot_reference: Mapped[str] = mapped_column(String(128), nullable=False)
    report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class RootCauseCandidateRecord(Base):
    """Candidate contributing factor for a RootCauseAnalysis."""

    __tablename__ = "root_cause_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("root_cause_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    entity_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    factor_name: Mapped[str] = mapped_column(String(512), nullable=False)
    factor_role: Mapped[str] = mapped_column(String(64), nullable=False, default="unknown")
    classification_method: Mapped[str] = mapped_column(String(64), nullable=False, default="rule_based")
    classification_rationale: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_relation_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    rank_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    composite_rank_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    ranking_profile: Mapped[str] = mapped_column(String(64), nullable=False, default="balanced")

    extraction_status: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    review_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="pending")
    publication_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unpublished")
    limitations_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class FactorAssessmentRecord(Base):
    """Per-dimension evidence assessment for a RootCauseCandidate."""

    __tablename__ = "factor_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    candidate_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("root_cause_candidates.candidate_id", ondelete="CASCADE"), index=True, nullable=False
    )
    dimension: Mapped[str] = mapped_column(String(64), nullable=False)
    value: Mapped[str] = mapped_column(String(32), nullable=False)
    numeric_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    contradicting_evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    assessment_method: Mapped[str] = mapped_column(String(64), nullable=False, default="rule_based")
    limitations_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class CandidateEvidenceLinkRecord(Base):
    """Traceable link between a root-cause candidate and supporting/contradicting evidence."""

    __tablename__ = "candidate_evidence_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    link_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    candidate_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("root_cause_candidates.candidate_id", ondelete="CASCADE"), index=True, nullable=False
    )
    evidence_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    claim_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    document_id: Mapped[str] = mapped_column(String(64), nullable=False)
    stance: Mapped[str] = mapped_column(String(32), nullable=False)  # supports | contradicts | contextualizes
    quote_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="uploaded_document")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class CandidatePathRecord(Base):
    """Persisted Knowledge Graph path connecting a candidate factor to the target issue."""

    __tablename__ = "candidate_paths"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    path_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("root_cause_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    candidate_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("root_cause_candidates.candidate_id", ondelete="CASCADE"), index=True, nullable=False
    )
    hop_count: Mapped[int] = mapped_column(Integer, nullable=False)
    node_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    relationship_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    relationship_types_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    causal_statuses_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class AlternativeExplanationRecord(Base):
    """Competing alternative explanation grouping candidate factors."""

    __tablename__ = "alternative_explanations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alternative_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("root_cause_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    explanation_summary: Mapped[str] = mapped_column(Text, nullable=False)
    candidate_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    supporting_evidence_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    contradicting_evidence_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    assumptions_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    limitations_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    missing_information_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class AnalysisAssumptionRecord(Base):
    """Explicit assumption recorded during a Root Cause Analysis."""

    __tablename__ = "analysis_assumptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assumption_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("root_cause_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    scope: Mapped[str] = mapped_column(String(128), nullable=False, default="general")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class EvidenceGapRecord(Base):
    """Identified missing evidence or validation gap in a Root Cause Analysis."""

    __tablename__ = "evidence_gaps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    gap_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("root_cause_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    gap_type: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    affected_candidate_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    why_it_matters: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_information_needed: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ExpertReviewRecord(Base):
    """Immutable expert review audit record for root-cause candidates."""

    __tablename__ = "expert_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    candidate_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("root_cause_candidates.candidate_id", ondelete="CASCADE"), index=True, nullable=False
    )
    reviewer_id: Mapped[str] = mapped_column(String(128), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_references_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


# ---------------------------------------------------------------------------
# Sprint 5B — System Thinking & Causal Loop Analysis ORM Models
# ---------------------------------------------------------------------------


class SystemThinkingAnalysisRecord(Base):
    """Authoritative System Thinking analysis session record (Sprint 5B)."""

    __tablename__ = "system_thinking_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    analysis_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    target_issue_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    target_issue_name: Mapped[str] = mapped_column(String(512), nullable=False)
    root_cause_analysis_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    geographic_scope: Mapped[str | None] = mapped_column(String(255), nullable=True)
    temporal_scope: Mapped[str | None] = mapped_column(String(128), nullable=True)
    domain_filters_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    analysis_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="completed")
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_review")

    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)
    configuration_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    provenance_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class SystemVariableRecord(Base):
    """Conceptual system variable extracted and normalized from governed sources."""

    __tablename__ = "system_variables"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    variable_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("system_thinking_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    canonical_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    variable_type: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    domain: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    geographic_scope: Mapped[str | None] = mapped_column(String(255), nullable=True)
    temporal_scope: Mapped[str | None] = mapped_column(String(128), nullable=True)

    source_claim_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    source_evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    source_node_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False, default="rule_based")
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")
    validation_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="draft")
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_review")
    provenance_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class VariableAliasRecord(Base):
    """Alias and merge audit trail for system variable normalization."""

    __tablename__ = "variable_aliases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alias_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    variable_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("system_variables.variable_id", ondelete="CASCADE"), index=True, nullable=False
    )
    analysis_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    alias_text: Mapped[str] = mapped_column(String(255), nullable=False)
    matching_method: Mapped[str] = mapped_column(String(64), nullable=False)
    similarity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    approved_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class CausalRelationshipRecord(Base):
    """Directed qualitative causal or associative relationship between two system variables."""

    __tablename__ = "causal_relationships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    relationship_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("system_thinking_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    source_variable_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("system_variables.variable_id", ondelete="CASCADE"), index=True, nullable=False
    )
    target_variable_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("system_variables.variable_id", ondelete="CASCADE"), index=True, nullable=False
    )
    relationship_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="unknown")
    polarity: Mapped[str] = mapped_column(String(16), index=True, nullable=False, default="unknown")
    polarity_rationale: Mapped[str] = mapped_column(Text, nullable=False, default="")
    mechanism_description: Mapped[str] = mapped_column(Text, nullable=False, default="")

    claim_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    contradicting_evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    source_document_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    source_spans_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    assumptions_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False, default="rule_based")
    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")
    validation_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="draft")
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_review")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class FeedbackLoopRecord(Base):
    """Detected closed feedback loop classified as reinforcing, balancing, or unclassified."""

    __tablename__ = "feedback_loops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    loop_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("system_thinking_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    loop_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="unclassified")
    negative_edge_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    has_unknown_polarity: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_association_only: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    variable_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    relationship_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    evidence_coverage: Mapped[str] = mapped_column(String(32), nullable=False, default="none")
    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")

    validation_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="draft")
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_review")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class FeedbackLoopEdgeRecord(Base):
    """Ordered edge membership within a detected feedback loop."""

    __tablename__ = "feedback_loop_edges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    loop_edge_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    loop_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("feedback_loops.loop_id", ondelete="CASCADE"), index=True, nullable=False
    )
    relationship_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("causal_relationships.relationship_id", ondelete="CASCADE"), index=True, nullable=False
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)


class DelayAssessmentRecord(Base):
    """Time-delay assessment attached to a causal relationship."""

    __tablename__ = "delay_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    delay_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("system_thinking_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    relationship_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("causal_relationships.relationship_id", ondelete="CASCADE"), index=True, nullable=False
    )
    delay_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    delay_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    delay_unit: Mapped[str | None] = mapped_column(String(16), nullable=True)
    delay_source_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    delay_rationale: Mapped[str] = mapped_column(Text, nullable=False, default="")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class SystemAssumptionRecord(Base):
    """Explicit modeling assumption or uncertainty finding in a System Thinking analysis."""

    __tablename__ = "system_assumptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assumption_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("system_thinking_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="uncertainty")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    affected_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class SystemValidationRecord(Base):
    """Immutable expert validation audit log for variables, relationships, and feedback loops."""

    __tablename__ = "system_validations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    validation_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("system_thinking_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    target_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)  # variable | relationship | loop
    target_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    reviewer_id: Mapped[str] = mapped_column(String(128), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_state_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    new_state_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class SystemModelVersionRecord(Base):
    """Immutable version snapshot of a System Thinking model preserving historical reviewed models."""

    __tablename__ = "system_model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("system_thinking_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    change_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


# ---------------------------------------------------------------------------
# Sprint 6A — SDG & National Policy Alignment ORM Models
# ---------------------------------------------------------------------------


class SDGFrameworkRecord(Base):
    """Versioned SDG framework metadata preserving historical releases."""

    __tablename__ = "sdg_frameworks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    framework_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    framework_version: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    publishing_organization: Mapped[str] = mapped_column(String(255), nullable=False)
    publication_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    effective_from: Mapped[str | None] = mapped_column(String(32), nullable=True)
    effective_to: Mapped[str | None] = mapped_column(String(32), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    retrieval_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="en")
    change_history_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class SDGGoalRecord(Base):
    """Official UN SDG Goal tied to a specific framework version."""

    __tablename__ = "sdg_goals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    goal_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    framework_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("sdg_frameworks.framework_id", ondelete="CASCADE"), index=True, nullable=False
    )
    goal_code: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    goal_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    labels_json: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False, default=dict)
    source_reference: Mapped[str | None] = mapped_column(String(512), nullable=True)


class SDGTargetRecord(Base):
    """Official UN SDG Target under an SDG Goal."""

    __tablename__ = "sdg_targets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    target_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    goal_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("sdg_goals.goal_id", ondelete="CASCADE"), index=True, nullable=False
    )
    framework_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    target_code: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    labels_json: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False, default=dict)
    source_reference: Mapped[str | None] = mapped_column(String(512), nullable=True)


class SDGIndicatorRecord(Base):
    """Official UN SDG Indicator under an SDG Target."""

    __tablename__ = "sdg_indicators"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    indicator_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    target_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("sdg_targets.target_id", ondelete="CASCADE"), index=True, nullable=False
    )
    framework_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    indicator_code: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    tier: Mapped[str | None] = mapped_column(String(32), nullable=True)
    unit: Mapped[str | None] = mapped_column(String(128), nullable=True)
    source_reference: Mapped[str | None] = mapped_column(String(512), nullable=True)


class PolicyDocumentRecord(Base):
    """Registered national, ministerial, regional, or institutional policy document."""

    __tablename__ = "policy_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    policy_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    document_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    issuing_authority: Mapped[str] = mapped_column(String(255), nullable=False)
    jurisdiction: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    country: Mapped[str] = mapped_column(String(128), index=True, nullable=False, default="Indonesia")
    policy_level: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    legal_status: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="active")
    domain: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    publication_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    effective_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    expiry_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    source_document_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    supersedes_document_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    amended_by_document_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="official_policy")
    verification_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="unverified")
    extraction_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class PolicyProvisionRecord(Base):
    """Structured policy provision/element extracted from a PolicyDocument."""

    __tablename__ = "policy_provisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provision_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    policy_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("policy_documents.policy_id", ondelete="CASCADE"), index=True, nullable=False
    )
    element_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    section_heading: Mapped[str | None] = mapped_column(String(255), nullable=True)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    table_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    row_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_text: Mapped[str] = mapped_column(Text, nullable=False)
    target_populations_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    geographic_scope: Mapped[str | None] = mapped_column(String(255), nullable=True)
    temporal_scope: Mapped[str | None] = mapped_column(String(128), nullable=True)
    responsible_institution: Mapped[str | None] = mapped_column(String(255), nullable=True)
    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False, default="rule_based")
    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class PolicyIndicatorRecord(Base):
    """Performance indicator extracted from a PolicyDocument."""

    __tablename__ = "policy_indicators"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    policy_indicator_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    policy_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("policy_documents.policy_id", ondelete="CASCADE"), index=True, nullable=False
    )
    provision_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    target_value: Mapped[str | None] = mapped_column(String(128), nullable=True)
    unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class PolicyRelationshipRecord(Base):
    """Legal/administrative relationship between two policy documents."""

    __tablename__ = "policy_relationships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    relationship_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    source_policy_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("policy_documents.policy_id", ondelete="CASCADE"), index=True, nullable=False
    )
    target_policy_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("policy_documents.policy_id", ondelete="CASCADE"), index=True, nullable=False
    )
    relationship_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class AlignmentAnalysisRecord(Base):
    """Authoritative Sprint 6A SDG & Policy Alignment session record."""

    __tablename__ = "alignment_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    analysis_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    issue_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    root_cause_analysis_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    system_thinking_analysis_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    framework_version: Mapped[str] = mapped_column(String(64), nullable=False)
    country: Mapped[str] = mapped_column(String(128), nullable=False, default="Indonesia")
    province: Mapped[str | None] = mapped_column(String(128), nullable=True)
    regency: Mapped[str | None] = mapped_column(String(128), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)
    configuration_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class AlignmentCandidateRecord(Base):
    """Candidate SDG Target or Policy Provision alignment with epistemic & assessment status."""

    __tablename__ = "alignment_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("alignment_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    alignment_layer: Mapped[str] = mapped_column(String(32), index=True, nullable=False)  # sdg | policy
    target_ref_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    target_code: Mapped[str] = mapped_column(String(64), nullable=False)
    target_title: Mapped[str] = mapped_column(Text, nullable=False)
    policy_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)

    alignment_classification: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    assessment_status: Mapped[str] = mapped_column(String(64), nullable=False, default="assessed")
    evidence_status: Mapped[str] = mapped_column(String(64), nullable=False, default="insufficient_evidence")
    matching_methods_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    matching_rationale: Mapped[str] = mapped_column(Text, nullable=False, default="")
    composite_rank_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    source_references_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)

    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")
    validation_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="unvalidated")
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class AlignmentAssessmentRecord(Base):
    """Per-dimension assessment for an AlignmentCandidate."""

    __tablename__ = "alignment_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    candidate_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("alignment_candidates.candidate_id", ondelete="CASCADE"), index=True, nullable=False
    )
    dimension: Mapped[str] = mapped_column(String(64), nullable=False)
    value: Mapped[str] = mapped_column(String(32), nullable=False)
    numeric_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_refs_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    contradicting_refs_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    assessment_method: Mapped[str] = mapped_column(String(64), nullable=False, default="rule_based")
    limitations_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)


class PolicyGapRecord(Base):
    """Evidence-grounded policy coverage gap with repository scope limitations."""

    __tablename__ = "policy_gaps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    gap_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("alignment_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    gap_type: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    related_issue_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    related_sdg_targets_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    related_policy_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    relevant_provision_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    assessment_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_review")
    limitations_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class PolicyConflictRecord(Base):
    """Candidate policy overlap, inconsistency, or trade-off backed by compared provisions."""

    __tablename__ = "policy_conflicts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conflict_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("alignment_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    conflict_type: Mapped[str] = mapped_column(String(64), nullable=False)
    policy_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    provision_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    comparison_rationale: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_excerpts_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    uncertainty: Mapped[str] = mapped_column(Text, nullable=False, default="")
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_review")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ExpertAlignmentReviewRecord(Base):
    """Immutable expert review audit record for Sprint 6A alignment candidates."""

    __tablename__ = "expert_alignment_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    candidate_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("alignment_candidates.candidate_id", ondelete="CASCADE"), index=True, nullable=False
    )
    reviewer_id: Mapped[str] = mapped_column(String(128), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_references_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


# ---------------------------------------------------------------------------
# Sprint 6B — Intervention Design & Strategy Generation ORM Models
# ---------------------------------------------------------------------------


class InterventionAnalysisRecord(Base):
    """Authoritative Sprint 6B Intervention Design session record."""

    __tablename__ = "intervention_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    analysis_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    issue_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    root_cause_analysis_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    system_thinking_analysis_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    alignment_analysis_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="extracted")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    configuration_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    provenance_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class InterventionPointRecord(Base):
    """Identified strategic intervention point in the problem/system structure."""

    __tablename__ = "intervention_points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    intervention_point_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("intervention_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    related_issue_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    related_cause_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    related_variable_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    related_relationship_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    related_loop_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    supporting_evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    policy_alignment_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    dimensions_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    assumptions_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    uncertainty: Mapped[str] = mapped_column(Text, nullable=False, default="")
    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False, default="rule_based")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class InterventionCandidateRecord(Base):
    """Structured intervention alternative linked to upstream analyses, SDG, and policies."""

    __tablename__ = "intervention_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    intervention_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("intervention_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    intervention_type: Mapped[str] = mapped_column(String(64), nullable=False)
    time_horizon: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    proposed_start_period: Mapped[str | None] = mapped_column(String(64), nullable=True)
    proposed_duration: Mapped[str | None] = mapped_column(String(64), nullable=True)

    target_issue_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    target_cause_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    intervention_point_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    related_variable_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    related_relationship_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    related_sdg_target_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    related_policy_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    target_populations_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    stakeholders_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    resource_requirements_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    expected_outputs_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    expected_outcomes_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    potential_impacts_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    assumptions_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    generation_method: Mapped[str] = mapped_column(String(64), nullable=False, default="deterministic_template")
    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="generated_candidate")
    validation_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="unvalidated")
    review_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class FeasibilityAssessmentRecord(Base):
    """6-dimension feasibility assessment for an intervention candidate."""

    __tablename__ = "feasibility_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    intervention_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("intervention_candidates.intervention_id", ondelete="CASCADE"), index=True, nullable=False
    )
    dimension: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="not_assessed")
    rating: Mapped[str | None] = mapped_column(String(32), nullable=True)
    rationale: Mapped[str] = mapped_column(Text, nullable=False, default="")
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    assumptions_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    missing_information_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    assessment_method: Mapped[str] = mapped_column(String(64), nullable=False, default="rule_based")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class InterventionRiskRecord(Base):
    """Structured risk record distinguishing documented vs generated vs expert-validated risks."""

    __tablename__ = "intervention_risks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    risk_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    intervention_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("intervention_candidates.intervention_id", ondelete="CASCADE"), index=True, nullable=False
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    potential_cause: Mapped[str] = mapped_column(Text, nullable=False, default="")
    potential_consequence: Mapped[str] = mapped_column(Text, nullable=False, default="")
    likelihood_assessment: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    severity_assessment: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    mitigation_options_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    assumptions_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    risk_origin: Mapped[str] = mapped_column(String(64), nullable=False, default="ai_generated_candidate")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class InterventionDependencyRecord(Base):
    """Directed dependency link between two intervention candidates."""

    __tablename__ = "intervention_dependencies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dependency_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    source_intervention_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("intervention_candidates.intervention_id", ondelete="CASCADE"), index=True, nullable=False
    )
    target_intervention_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("intervention_candidates.intervention_id", ondelete="CASCADE"), index=True, nullable=False
    )
    dependency_type: Mapped[str] = mapped_column(String(32), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False, default="")
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    assumptions_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class TheoryOfChangeRecord(Base):
    """Versioned Theory of Change separating inputs, activities, outputs, outcomes, and impacts."""

    __tablename__ = "theories_of_change"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    toc_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    intervention_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("intervention_candidates.intervention_id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    inputs_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    activities_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    outputs_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    outcomes_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    impacts_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    causal_links_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    assumptions_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    external_factors_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class MonitoringIndicatorRecord(Base):
    """MEL indicator across input, activity, output, outcome, or impact level."""

    __tablename__ = "monitoring_indicators"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    indicator_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    intervention_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("intervention_candidates.intervention_id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    indicator_level: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    calculation_formula: Mapped[str] = mapped_column(String(512), nullable=False)
    unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    baseline_value: Mapped[str | None] = mapped_column(String(128), nullable=True)
    baseline_status: Mapped[str] = mapped_column(String(32), nullable=False, default="baseline_required")
    target_value: Mapped[str | None] = mapped_column(String(128), nullable=True)
    target_status: Mapped[str] = mapped_column(String(32), nullable=False, default="target_not_defined")
    measurement_frequency: Mapped[str] = mapped_column(String(64), nullable=False, default="quarterly")
    data_source: Mapped[str] = mapped_column(String(255), nullable=False, default="measurement_plan_required")
    responsible_party: Mapped[str | None] = mapped_column(String(255), nullable=True)
    disaggregation_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    measurement_limitations: Mapped[str] = mapped_column(Text, nullable=False, default="")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class InterventionComparisonRecord(Base):
    """Persisted multi-dimensional comparison session between intervention candidates."""

    __tablename__ = "intervention_comparisons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    comparison_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    candidate_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    weights_json: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    comparison_result_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class InterventionReviewRecord(Base):
    """Immutable expert review audit record for Sprint 6B intervention candidates."""

    __tablename__ = "intervention_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    intervention_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("intervention_candidates.intervention_id", ondelete="CASCADE"), index=True, nullable=False
    )
    reviewer_id: Mapped[str] = mapped_column(String(128), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_references_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


# ---------------------------------------------------------------------------
# Sprint 7A — Program Registry & Program Matching ORM Models
# ---------------------------------------------------------------------------


class ProgramRecord(Base):
    """Authoritative Program Registry record (Sprint 7A)."""

    __tablename__ = "programs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    program_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    program_code: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    name: Mapped[str] = mapped_column(String(512), index=True, nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(512), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    program_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    categories_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    domains_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    implementing_orgs_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    funding_orgs_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    objectives_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    activities_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    planned_outputs_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    intended_outcomes_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    target_population_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    locations_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    start_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    end_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    program_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="unknown")
    budget: Mapped[float | None] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(16), nullable=False, default="IDR")
    capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    resource_requirements_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)

    issue_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    cause_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    intervention_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    sdg_target_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    policy_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    source_type: Mapped[str] = mapped_column(String(64), nullable=False, default="manual_registration")
    validation_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="unvalidated")
    review_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="pending")
    provenance_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class ProgramDuplicateCandidateRecord(Base):
    """Candidate duplicate pair between two programs flagged for human review."""

    __tablename__ = "program_duplicate_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    duplicate_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    program_a_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("programs.program_id", ondelete="CASCADE"), index=True, nullable=False
    )
    program_b_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("programs.program_id", ondelete="CASCADE"), index=True, nullable=False
    )
    similarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    match_reason: Mapped[str] = mapped_column(Text, nullable=False)
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_review")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ProgramMatchAnalysisRecord(Base):
    """Sprint 7A Program Matching session record."""

    __tablename__ = "program_match_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    analysis_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    issue_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    root_cause_analysis_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    intervention_analysis_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)
    configuration_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ProgramMatchCandidateRecord(Base):
    """Candidate program match with dimension profile and review status."""

    __tablename__ = "program_match_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("program_match_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    program_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("programs.program_id", ondelete="CASCADE"), index=True, nullable=False
    )
    program_name: Mapped[str] = mapped_column(String(512), nullable=False)
    matching_methods_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    composite_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    assessment_status: Mapped[str] = mapped_column(String(32), nullable=False, default="requires_review")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ProgramMatchAssessmentRecord(Base):
    """Dimension-level compatibility assessment for a ProgramMatchCandidate."""

    __tablename__ = "program_match_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    candidate_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("program_match_candidates.candidate_id", ondelete="CASCADE"), index=True, nullable=False
    )
    dimension: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    result: Mapped[str] = mapped_column(String(32), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_refs_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    missing_information_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    assessment_method: Mapped[str] = mapped_column(String(64), nullable=False, default="rule_based")


class ProgramCoverageGapRecord(Base):
    """Program coverage gap across issue, cause, intervention, geo, population, SDG, and policy."""

    __tablename__ = "program_coverage_gaps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    gap_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("program_match_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    coverage_level: Mapped[str] = mapped_column(String(64), nullable=False)
    target_entity: Mapped[str] = mapped_column(String(255), nullable=False)
    coverage_status: Mapped[str] = mapped_column(String(32), nullable=False)
    relevant_program_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    missing_information_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    search_scope_note: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ProgramOverlapRecord(Base):
    """Detected overlap, complementarity, dependency, or conflict between two programs."""

    __tablename__ = "program_overlaps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    overlap_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("program_match_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    program_a_id: Mapped[str] = mapped_column(String(64), nullable=False)
    program_b_id: Mapped[str] = mapped_column(String(64), nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(32), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    assumptions_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ProgramReviewRecord(Base):
    """Immutable human review audit record for Program Registry and Program Match candidates."""

    __tablename__ = "program_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    target_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)  # program | match_candidate
    target_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    reviewer_id: Mapped[str] = mapped_column(String(128), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


# ---------------------------------------------------------------------------
# Sprint 7B — Program Portfolio Optimization ORM Models
# ---------------------------------------------------------------------------


class PortfolioAnalysisRecord(Base):
    """Authoritative Sprint 7B Portfolio Optimization session record."""

    __tablename__ = "portfolio_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    analysis_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    budget: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(16), nullable=False, default="IDR")
    issue_priorities_json: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    objective_config_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    constraints_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    dataset_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ProgramContributionRecord(Base):
    """Provenance-backed Program–Issue contribution matrix cell."""

    __tablename__ = "program_contributions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    contribution_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("portfolio_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    program_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    issue_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    contribution_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    contribution_scale: Mapped[str] = mapped_column(String(32), nullable=False, default="0_to_1")
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    assessment_method: Mapped[str] = mapped_column(String(64), nullable=False, default="unknown")
    assessment_rationale: Mapped[str] = mapped_column(Text, nullable=False, default="")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    reviewer_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class PortfolioScenarioRecord(Base):
    """Immutable planning scenario snapshot (baseline, optimistic, conservative, custom)."""

    __tablename__ = "portfolio_scenarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scenario_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    analysis_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    scenario_type: Mapped[str] = mapped_column(String(32), nullable=False, default="baseline")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    budget: Mapped[float] = mapped_column(Float, nullable=False)
    issue_weights_json: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    contribution_snapshot_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    program_cost_snapshot_json: Mapped[dict[str, float | None]] = mapped_column(JSON, nullable=False, default=dict)
    constraint_config_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    objective_config_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    assumptions_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class PortfolioSolutionRecord(Base):
    """Solver solution and explainability record (never overwritten on new runs)."""

    __tablename__ = "portfolio_solutions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    solution_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    analysis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("portfolio_analyses.analysis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    scenario_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    solver_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    objective_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    best_bound: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    selected_programs_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    unselected_programs_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    issue_coverage_json: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    constraint_statuses_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    diagnostics_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class OptimizationRunRecord(Base):
    """Reproducible solver execution metadata record."""

    __tablename__ = "optimization_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    solution_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("portfolio_solutions.solution_id", ondelete="CASCADE"), index=True, nullable=False
    )
    solver_name: Mapped[str] = mapped_column(String(64), nullable=False)
    solver_version: Mapped[str] = mapped_column(String(64), nullable=False)
    solver_status: Mapped[str] = mapped_column(String(32), nullable=False)
    runtime_ms: Mapped[float] = mapped_column(Float, nullable=False)
    scaling_factor: Mapped[int] = mapped_column(Integer, nullable=False, default=1000)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    dataset_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    constraint_snapshot_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    objective_config_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class PortfolioReviewRecord(Base):
    """Immutable human review audit record for portfolio optimization solutions."""

    __tablename__ = "portfolio_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    solution_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("portfolio_solutions.solution_id", ondelete="CASCADE"), index=True, nullable=False
    )
    reviewer_id: Mapped[str] = mapped_column(String(128), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


# ---------------------------------------------------------------------------
# Sprint 8A — Multi-Agent Orchestration ORM Models
# ---------------------------------------------------------------------------


class OrchestrationRunRecord(Base):
    """Authoritative Sprint 8A LangGraph orchestration workflow run record."""

    __tablename__ = "orchestration_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    project_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_project")
    workflow_version: Mapped[str] = mapped_column(String(64), nullable=False)
    problem_statement: Mapped[str] = mapped_column(Text, nullable=False)
    issue_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="running")
    current_step: Mapped[str] = mapped_column(String(64), nullable=False, default="research_agent")
    require_human_approval: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    approval_status: Mapped[str] = mapped_column(String(32), nullable=False, default="not_required")
    state_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    request_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class AgentExecutionLogRecord(Base):
    """Per-agent step execution log with provenance, latency, retry count, and structured output IDs."""

    __tablename__ = "agent_execution_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    log_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("orchestration_runs.run_id", ondelete="CASCADE"), index=True, nullable=False
    )
    agent_name: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # completed | skipped | failed
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duration_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    input_refs_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    output_refs_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class OrchestrationApprovalRecord(Base):
    """Immutable human-in-the-loop approval record for paused orchestration workflows."""

    __tablename__ = "orchestration_approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    approval_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("orchestration_runs.run_id", ondelete="CASCADE"), index=True, nullable=False
    )
    reviewer_id: Mapped[str] = mapped_column(String(128), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)  # approved | rejected
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class WorkflowCheckpointRecord(Base):
    """Persistent LangGraph state checkpoint isolated by tenant, project, and run."""

    __tablename__ = "workflow_checkpoints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    checkpoint_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("orchestration_runs.run_id", ondelete="CASCADE"), index=True, nullable=False
    )
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    project_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_project")
    step_name: Mapped[str] = mapped_column(String(64), nullable=False)
    state_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class WorkflowEventRecord(Base):
    """Immutable workflow lifecycle event audit log & SSE replay store."""

    __tablename__ = "workflow_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("orchestration_runs.run_id", ondelete="CASCADE"), index=True, nullable=False
    )
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    event_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    event_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    sequence_number: Mapped[int] = mapped_column(Integer, index=True, nullable=False, default=1)
    agent_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    correlation_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    detail: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class NotificationRecord(Base):
    """Persistent, tenant-isolated institutional notification record (Sprint 10C)."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    notification_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    recipient_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    category: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    notification_type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    resource_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resource_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    target_route: Mapped[str | None] = mapped_column(String(255), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, index=True, nullable=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


# ---------------------------------------------------------------------------
# Sprint 8B — Decision Synthesis & Report Intelligence ORM Models
# ---------------------------------------------------------------------------


class DecisionSynthesisRecord(Base):
    """Authoritative Sprint 8B Decision Synthesis session record."""

    __tablename__ = "decision_syntheses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    synthesis_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    workflow_run_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    project_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_project")
    synthesis_status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    is_partial: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False)
    synthesis_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class DecisionReportRecord(Base):
    """Versioned Policy Intelligence Decision Report."""

    __tablename__ = "decision_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    synthesis_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("decision_syntheses.synthesis_id", ondelete="CASCADE"), index=True, nullable=False
    )
    workflow_run_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    project_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_project")
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    current_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    review_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="pending_review")
    report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    generated_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class ReportVersionRecord(Base):
    """Immutable historical version snapshot of a DecisionReport."""

    __tablename__ = "report_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    report_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("decision_reports.report_id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    change_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    report_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="analyst")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ReportReviewRecord(Base):
    """Immutable human review audit record for DecisionReports."""

    __tablename__ = "report_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    report_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("decision_reports.report_id", ondelete="CASCADE"), index=True, nullable=False
    )
    reviewer_id: Mapped[str] = mapped_column(String(128), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    reviewed_version: Mapped[int] = mapped_column(Integer, nullable=False)
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


# ---------------------------------------------------------------------------
# Sprint 8C — Agent Evaluation, Reliability & Benchmarking Models
# ---------------------------------------------------------------------------


class EvaluationSuiteRecord(Base):
    """Registered evaluation benchmark suite."""

    __tablename__ = "evaluation_suites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    suite_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    evaluator_names_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    version: Mapped[str] = mapped_column(String(64), nullable=False, default="v1.0")
    created_by: Mapped[str] = mapped_column(String(128), nullable=False, default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class BenchmarkDatasetRecord(Base):
    """Versioned benchmark dataset."""

    __tablename__ = "benchmark_datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(64), nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(64), nullable=False, default="1.0.0")
    source_type: Mapped[str] = mapped_column(String(64), nullable=False, default="curated_benchmark")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class BenchmarkSampleRecord(Base):
    """Individual benchmark test sample with optional document group for leakage prevention."""

    __tablename__ = "benchmark_samples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sample_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    dataset_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("benchmark_datasets.dataset_id", ondelete="CASCADE"), index=True, nullable=False
    )
    document_group_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    split: Mapped[str] = mapped_column(String(32), nullable=False, default="test")
    input_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class GroundTruthAnnotationRecord(Base):
    """Ground-truth annotation for a benchmark sample (distinguishes synthetic vs expert-validated)."""

    __tablename__ = "ground_truth_annotations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    annotation_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    sample_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("benchmark_samples.sample_id", ondelete="CASCADE"), index=True, nullable=False
    )
    expected_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    annotator_id: Mapped[str] = mapped_column(String(128), nullable=False, default="expert")
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unvalidated")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class EvaluationRunRecord(Base):
    """Persisted evaluation run with full reproducibility metadata."""

    __tablename__ = "evaluation_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    suite_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    dataset_version: Mapped[str] = mapped_column(String(64), nullable=False, default="1.0.0")
    model_version: Mapped[str] = mapped_column(String(128), nullable=False, default="deterministic-v1")
    agent_versions_json: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False, default=dict)
    prompt_versions_json: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False, default=dict)
    tool_versions_json: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False, default=dict)
    workflow_version: Mapped[str] = mapped_column(String(64), nullable=False, default="orch-langgraph-8a-v1.0")
    knowledge_snapshot: Mapped[str] = mapped_column(String(128), nullable=False, default="kb-snap-0")
    graph_snapshot: Mapped[str] = mapped_column(String(128), nullable=False, default="kg-snap-0")
    configuration_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    random_seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    execution_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="completed")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class EvaluationMetricRecord(Base):
    """Individual metric value recorded for an EvaluationRun."""

    __tablename__ = "evaluation_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    metric_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("evaluation_runs.run_id", ondelete="CASCADE"), index=True, nullable=False
    )
    evaluator_name: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    metric_name: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    metric_value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False, default="score")
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class EvaluationResultRecord(Base):
    """Full structured output of an EvaluationRun."""

    __tablename__ = "evaluation_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    result_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("evaluation_runs.run_id", ondelete="CASCADE"), index=True, nullable=False
    )
    summary_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class AgentQualityAssessmentRecord(Base):
    """Per-agent quality assessment record."""

    __tablename__ = "agent_quality_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    run_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    agent_name: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="evaluated")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class EvidenceGroundingAssessmentRecord(Base):
    """Evidence grounding & hallucination check record."""

    __tablename__ = "evidence_grounding_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    grounding_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    workflow_run_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    overall_status: Mapped[str] = mapped_column(String(32), nullable=False)
    supported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    partially_supported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unsupported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    contradicted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    not_assessed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    findings_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ConsistencyAssessmentRecord(Base):
    """Cross-agent consistency assessment record."""

    __tablename__ = "consistency_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    consistency_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    workflow_run_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    overall_consistent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    checks_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ReliabilityTestRecord(Base):
    """Reliability & resilience test execution record."""

    __tablename__ = "reliability_tests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    test_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    scenario: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    graceful_degradation: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    false_success_prevented: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    details_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class PerformanceMeasurementRecord(Base):
    """Latency and runtime performance measurement record."""

    __tablename__ = "performance_measurements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    measurement_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    run_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    component_name: Mapped[str] = mapped_column(String(64), nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class HumanEvaluationRecord(Base):
    """Expert human evaluation record for qualitative dimensions."""

    __tablename__ = "human_evaluations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    human_eval_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    run_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    evaluator_id: Mapped[str] = mapped_column(String(128), nullable=False)
    scores_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ModelComparisonRecord(Base):
    """Historical comparison across system/model/dataset versions."""

    __tablename__ = "model_comparisons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    comparison_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    baseline_run_id: Mapped[str] = mapped_column(String(64), nullable=False)
    candidate_run_id: Mapped[str] = mapped_column(String(64), nullable=False)
    deltas_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class EvaluationReportRecord(Base):
    """Structured scientific & functional evaluation report."""

    __tablename__ = "evaluation_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class EvaluationVersionRecord(Base):
    """Version snapshot of evaluation engine/suite configuration."""

    __tablename__ = "evaluation_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    suite_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    version_tag: Mapped[str] = mapped_column(String(64), nullable=False)
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ConversationRecord(Base):
    """Persistent policy assistant conversation bound to tenant & project."""

    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    project_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_project")
    user_id: Mapped[str] = mapped_column(String(128), nullable=False, default="anonymous")
    title: Mapped[str] = mapped_column(String(255), nullable=False, default="Percakapan Baru")
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="active")
    context_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    active_run_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    active_report_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ConversationMessageRecord(Base):
    """Individual user/assistant message within a conversation."""

    __tablename__ = "conversation_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    message_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    conversation_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    intent: Mapped[str | None] = mapped_column(String(64), nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ConversationAttachmentRecord(Base):
    """Document attachment linked to a conversation and DocumentIntelligence."""

    __tablename__ = "conversation_attachments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    attachment_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    conversation_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    document_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(32), nullable=False)
    extraction_status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    chunk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class UserRecord(Base):
    """Institutional user account stored in MySQL."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    roles_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    permissions_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    organization_id: Mapped[str] = mapped_column(String(64), nullable=False, default="ORG-POLICYMIND-01")
    organization_name: Mapped[str] = mapped_column(String(255), nullable=False, default="PolicyMind NGO Workspace")
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False, default="default_tenant")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

