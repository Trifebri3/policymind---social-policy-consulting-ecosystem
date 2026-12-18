"""Pydantic schemas for relation extraction requests and results."""

from typing import Any

from pydantic import BaseModel, Field

from app.schemas.nlp.entity import EntityRecordSchema
from app.schemas.nlp.relation import ExtractedRelationSchema


class RelationExtractRequest(BaseModel):
    """Request payload for extracting relations from text and NER entity references."""

    text: str = Field(..., min_length=1)
    document_id: str = Field(default="DOC-ADHOC", min_length=1, max_length=64)
    chunk_id: str = Field(default="CH-ADHOC", min_length=1, max_length=64)
    entities: list[EntityRecordSchema] = Field(default_factory=list)
    language: str | None = Field(default=None, max_length=16)
    max_candidates: int = Field(default=50, ge=1, le=500)
    persist: bool = Field(default=True)


class RelationExtractionResult(BaseModel):
    """Structured output from the modular relation extraction pipeline."""

    document_id: str
    chunk_id: str
    language: str
    relations: list[ExtractedRelationSchema]
    candidate_count: int
    statistical_model_status: dict[str, Any] = Field(default_factory=dict)
    algorithm_version: str
    warnings: list[str] = Field(default_factory=list)
