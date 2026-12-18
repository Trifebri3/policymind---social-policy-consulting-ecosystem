"""Pydantic schemas for Sprint 3C Named Entity Recognition (NER) entities and review."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

EntityValidationStatus = Literal["unvalidated", "reviewed", "verified", "expert_validated"]
OffsetTextType = Literal["original_text", "normalized_text"]


class EntityTypeDefinition(BaseModel):
    """Definition of a POLICYMIND entity category."""

    name: str
    code: str
    description: str


class EntityTypeRegistryResponse(BaseModel):
    """Versioned entity type registry response."""

    version: str
    entity_types: list[EntityTypeDefinition]


class EntityRecordSchema(BaseModel):
    """Extracted entity with exact character offsets, provenance, and governance status."""

    entity_id: str
    document_id: str
    chunk_id: str
    text: str
    normalized_name: str
    entity_type: str
    start_offset: int = Field(..., ge=0)
    end_offset: int = Field(..., ge=0)
    offset_text_type: OffsetTextType = Field(default="original_text")
    language: str = Field(default="unknown")
    extraction_method: str
    confidence: float | None = None
    validation_status: EntityValidationStatus = Field(default="unvalidated")
    source_type: str = Field(default="extracted")
    dictionary_version: str | None = None
    rule_id: str | None = None
    reviewer_note: str | None = None
    created_at: datetime


class ResolutionCandidate(BaseModel):
    """Candidate match for repeated or aliased entities requiring human review when ambiguous."""

    source_entity_id: str
    target_entity_id: str
    source_text: str
    target_text: str
    canonical_name: str
    entity_type: str
    match_type: Literal["exact", "alias", "fuzzy_ambiguous"]
    similarity_score: float
    requires_human_approval: bool = True


class EntityReviewRequest(BaseModel):
    """Request payload for reviewing/validating an extracted entity."""

    validation_status: EntityValidationStatus
    reviewer_note: str | None = Field(default=None, max_length=500)


class PaginatedEntitiesResponse(BaseModel):
    """Paginated list of extracted entities."""

    items: list[EntityRecordSchema]
    total: int
    page: int
    page_size: int
    total_pages: int
