"""Pydantic schemas for Sprint 4A Entity Resolution & Merge Governance."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ResolutionStatus = Literal["pending_review", "merged", "rejected", "new_entity"]


class EntityResolveRequest(BaseModel):
    """Request to run entity resolution for specific entity IDs or all unreviewed entities."""

    entity_ids: list[str] | None = None
    fuzzy_threshold: float = Field(default=0.78, ge=0.5, le=1.0)
    auto_approve_exact: bool = Field(default=False)


class EntityResolutionCandidateSchema(BaseModel):
    """Candidate match between two entity records with non-probabilistic matching score."""

    resolution_id: str
    source_entity_id: str
    target_entity_id: str
    original_surface_form: str
    target_surface_form: str
    canonical_name: str
    aliases: list[str] = Field(default_factory=list)
    entity_type: str
    matching_method: str
    matching_score: float | None = None
    score_note: str = Field(
        default="Matching score measures string/alias similarity, not a probability of identity."
    )
    resolution_status: ResolutionStatus = Field(default="pending_review")
    requires_human_approval: bool = True
    reviewer_id: str | None = None
    reviewer_note: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime


class EntityResolutionReviewRequest(BaseModel):
    """Reviewer decision on an entity resolution candidate (merge or reject)."""

    resolution_status: Literal["merged", "rejected"]
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    canonical_name: str | None = Field(default=None, max_length=512)
    reviewer_note: str | None = Field(default=None, max_length=500)


class EntityResolveResponse(BaseModel):
    """Summary of entity resolution execution."""

    evaluated_entities: int
    candidates_found: int
    auto_merged: int
    pending_review: int
    candidates: list[EntityResolutionCandidateSchema]


class PaginatedResolutionCandidatesResponse(BaseModel):
    """Paginated list of entity resolution candidates."""

    items: list[EntityResolutionCandidateSchema]
    total: int
    page: int
    page_size: int
    total_pages: int
