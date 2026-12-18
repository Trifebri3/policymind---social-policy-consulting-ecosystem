"""Pydantic schemas for NER extraction requests and structured results."""

from typing import Any

from pydantic import BaseModel, Field

from app.schemas.nlp.entity import EntityRecordSchema, OffsetTextType, ResolutionCandidate


class EntityExtractRequest(BaseModel):
    """Request payload for extracting development entities from text."""

    text: str = Field(..., min_length=1)
    document_id: str = Field(default="DOC-ADHOC", min_length=1, max_length=64)
    chunk_id: str = Field(default="CH-ADHOC", min_length=1, max_length=64)
    language: str | None = Field(default=None, max_length=16)
    use_normalized_text: bool = Field(default=False)
    persist: bool = Field(default=True)


class NerExtractionResult(BaseModel):
    """Structured output from the modular NER pipeline."""

    document_id: str
    chunk_id: str
    language: str
    offset_text_type: OffsetTextType
    source_text: str
    entities: list[EntityRecordSchema]
    overlapping_spans: list[dict[str, Any]] = Field(default_factory=list)
    resolution_candidates: list[ResolutionCandidate] = Field(default_factory=list)
    statistical_model_status: dict[str, Any] = Field(default_factory=dict)
    dictionary_version: str
    warnings: list[str] = Field(default_factory=list)
