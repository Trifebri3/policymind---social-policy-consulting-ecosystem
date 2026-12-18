"""Pydantic schemas for Sprint 3E Claim Extraction and Review."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ClaimType = Literal[
    "descriptive",
    "statistical",
    "causal",
    "normative",
    "predictive",
    "attribution",
    "unknown",
]
ClaimModality = Literal[
    "asserted",
    "possible",
    "probable",
    "suspected",
    "conditional",
    "unknown",
]
ClaimPolarity = Literal["positive", "negative", "unknown"]
ExtractionStatus = Literal["pending", "extracted", "failed"]
ReviewStatus = Literal["pending_review", "approved", "edited", "rejected"]
VerificationStatus = Literal["unverified", "partially_verified", "verified", "disputed"]


class ClaimExtractOptions(BaseModel):
    """Configurable options for claim extraction."""

    extract_atomic_claims: bool = Field(default=True)
    extract_attributes: bool = Field(default=True)
    link_evidence: bool = Field(default=True)


class ClaimExtractRequest(BaseModel):
    """Request payload to extract claims and link evidence from a document or text."""

    document_id: str = Field(..., min_length=1, max_length=64)
    chunk_ids: list[str] | None = Field(default=None)
    text: str | None = Field(default=None)
    language: str | None = Field(default=None, max_length=16)
    source_type: str = Field(default="extracted")
    options: ClaimExtractOptions = Field(default_factory=ClaimExtractOptions)


class ClaimSchema(BaseModel):
    """Structured candidate claim with separated extraction, review, and verification statuses."""

    claim_id: str
    document_id: str
    chunk_id: str
    sentence_id: str
    claim_text: str
    normalized_claim: str
    subject: str | None = None
    predicate: str | None = None
    object: str | None = None

    claim_type: ClaimType = Field(default="descriptive")
    modality: ClaimModality = Field(default="asserted")
    polarity: ClaimPolarity = Field(default="positive")
    temporal_scope: str | None = None
    geographic_scope: str | None = None
    qualifiers: list[str] = Field(default_factory=list)
    entity_refs: list[str] = Field(default_factory=list)

    extraction_method: str = Field(default="rule_based")
    algorithm_version: str
    extraction_status: ExtractionStatus = Field(default="extracted")
    review_status: ReviewStatus = Field(default="pending_review")
    verification_status: VerificationStatus = Field(default="unverified")
    source_type: str = Field(default="extracted")

    reviewer_id: str | None = None
    reviewer_note: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class ClaimReviewRequest(BaseModel):
    """Human review action for approving, editing, or rejecting a candidate claim."""

    review_status: ReviewStatus
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    reviewer_note: str | None = Field(default=None, max_length=500)
    # Optional attribute edits when review_status == 'edited'
    normalized_claim: str | None = None
    claim_type: ClaimType | None = None
    modality: ClaimModality | None = None
    polarity: ClaimPolarity | None = None
    subject: str | None = None
    predicate: str | None = None
    object: str | None = None


class PaginatedClaimsResponse(BaseModel):
    """Paginated list of candidate claims."""

    items: list[ClaimSchema]
    total: int
    page: int
    page_size: int
    total_pages: int
