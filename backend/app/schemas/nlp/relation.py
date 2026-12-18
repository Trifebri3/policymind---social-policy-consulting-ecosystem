"""Pydantic schemas for Sprint 3D Relation Extraction and governance."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

CausalStatus = Literal[
    "association",
    "reported_causal_claim",
    "mechanism_hypothesis",
    "expert_validated",
]
ModalityValue = Literal["certain", "possible", "uncertain"]
NegationPolarity = Literal["positive", "negative", "uncertain"]
RelationValidationStatus = Literal["unvalidated", "reviewed", "verified", "expert_validated"]
Directionality = Literal["directed", "undirected"]


class RelationTypeDefinition(BaseModel):
    """Definition of a POLICYMIND semantic relation type."""

    relation_type: str
    description: str
    valid_subject_types: list[str]
    valid_object_types: list[str]
    directionality: Directionality
    semantic_category: str


class RelationTypeRegistryResponse(BaseModel):
    """Versioned relation taxonomy response."""

    version: str
    relations: list[RelationTypeDefinition]


class ExtractedRelationSchema(BaseModel):
    """Extracted semantic relation with full evidence provenance and governance status."""

    relation_id: str
    subject_entity_id: str
    object_entity_id: str
    subject_text: str
    object_text: str
    subject_type: str
    object_type: str
    predicate: str
    normalized_predicate: str

    document_id: str
    chunk_id: str
    sentence_id: str

    evidence_text: str
    evidence_start_offset: int = Field(..., ge=0)
    evidence_end_offset: int = Field(..., ge=0)
    subject_start_offset: int = Field(..., ge=0)
    subject_end_offset: int = Field(..., ge=0)
    object_start_offset: int = Field(..., ge=0)
    object_end_offset: int = Field(..., ge=0)

    relation_trigger: str
    modality: ModalityValue = Field(default="certain")
    modality_trigger: str | None = None
    negation: bool = Field(default=False)
    polarity: NegationPolarity = Field(default="positive")
    negation_trigger: str | None = None
    causal_status: CausalStatus = Field(default="association")

    language: str = Field(default="unknown")
    extraction_method: str = Field(default="rule_based")
    algorithm_version: str
    confidence: float | None = None

    validation_status: RelationValidationStatus = Field(default="unvalidated")
    source_type: str = Field(default="extracted")
    reviewer_note: str | None = None
    created_at: datetime


class RelationReviewRequest(BaseModel):
    """Request payload for reviewing/validating an extracted relation."""

    validation_status: RelationValidationStatus
    causal_status: CausalStatus | None = None
    reviewer_note: str | None = Field(default=None, max_length=500)


class PaginatedRelationsResponse(BaseModel):
    """Paginated list of extracted relations."""

    items: list[ExtractedRelationSchema]
    total: int
    page: int
    page_size: int
    total_pages: int
