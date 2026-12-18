"""Pydantic schemas for Sprint 3E Evidence, Quality Metadata, and Claim-Evidence Links."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.nlp.claim import ClaimSchema, ReviewStatus

EvidenceRelationshipType = Literal["supports", "contradicts", "contextualizes", "mentions"]
QualityLevel = Literal["unknown", "low", "medium", "high"]


class EvidenceQualityDimension(BaseModel):
    """Independent qualitative assessment for one evidence quality dimension."""

    level: QualityLevel = Field(default="unknown")
    reason: str


class EvidenceQualityMetadata(BaseModel):
    """Six independent evidence quality dimensions (no composite score)."""

    source_provenance: EvidenceQualityDimension
    recency: EvidenceQualityDimension
    methodological_transparency: EvidenceQualityDimension
    geographic_fit: EvidenceQualityDimension
    independence: EvidenceQualityDimension
    relevance: EvidenceQualityDimension


class EvidenceSchema(BaseModel):
    """Source evidence quotation with document metadata and quality dimensions."""

    evidence_id: str
    document_id: str
    chunk_id: str
    quote_text: str
    page_number: int | None = None
    section: str | None = None
    author: str | None = None
    organization: str | None = None
    publication_date: str | None = None
    source_url: str | None = None
    doi: str | None = None
    methodology: str | None = None
    source_type: str = Field(default="uploaded_document")
    provenance: dict[str, Any] = Field(default_factory=dict)
    quality_metadata: EvidenceQualityMetadata
    created_at: datetime


class ClaimEvidenceLinkSchema(BaseModel):
    """Link between a candidate claim and a source evidence quotation."""

    link_id: str
    claim_id: str
    evidence_id: str
    document_id: str
    chunk_id: str
    quote_text: str
    relationship_type: EvidenceRelationshipType
    explanation: str
    evidence_start_offset: int = Field(..., ge=0)
    evidence_end_offset: int = Field(..., ge=0)
    extraction_method: str = Field(default="rule_based")
    algorithm_version: str
    validation_status: str = Field(default="unvalidated")
    review_status: ReviewStatus = Field(default="pending_review")
    reviewer_id: str | None = None
    reviewer_note: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime


class ClaimExtractResponse(BaseModel):
    """Response returned after running claim & evidence extraction."""

    document_id: str
    claims_extracted: int
    evidence_links_created: int
    validation_status: str = Field(default="unvalidated")
    verification_status: str = Field(default="unverified")
    claims: list[ClaimSchema]
    evidence_links: list[ClaimEvidenceLinkSchema]
    warnings: list[str] = Field(default_factory=list)


class EvidenceLinkReviewRequest(BaseModel):
    """Human review action for approving, editing, or rejecting a claim-evidence link."""

    review_status: ReviewStatus
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    relationship_type: EvidenceRelationshipType | None = None
    explanation: str | None = Field(default=None, max_length=1000)
    reviewer_note: str | None = Field(default=None, max_length=500)


class PaginatedEvidenceLinksResponse(BaseModel):
    """Paginated list of claim-evidence links."""

    items: list[ClaimEvidenceLinkSchema]
    total: int
    page: int
    page_size: int
    total_pages: int
