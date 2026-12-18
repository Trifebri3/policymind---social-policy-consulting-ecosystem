"""Pydantic schemas for Sprint 3F Embedding Generation and Model Registry."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

ContentType = Literal["document", "chunk", "issue", "entity", "relation", "claim", "evidence"]


class EmbeddingModelInfo(BaseModel):
    """Registered embedding model specification."""

    model_id: str
    model_name: str
    provider: str
    model_type: str
    language_support: list[str]
    embedding_dimension: int
    normalize_embeddings: bool
    query_prefix: str = ""
    document_prefix: str = ""
    version: str
    local_model_path: str | None = None
    active_status: bool = True
    is_available: bool = False


class EmbeddingModelsResponse(BaseModel):
    """List of registered embedding models."""

    models: list[EmbeddingModelInfo]
    active_model_id: str


class EmbeddingGenerateItem(BaseModel):
    """Single item to embed while preserving original text and provenance."""

    record_id: str = Field(..., min_length=1, max_length=64)
    content_type: ContentType
    text: str = Field(..., min_length=1)
    document_id: str = Field(..., min_length=1, max_length=64)
    chunk_id: str | None = None
    language: str = Field(default="unknown")
    domain: str | None = None
    source_type: str = Field(default="uploaded_document")
    validation_status: str = Field(default="unvalidated")
    provenance: dict[str, Any] = Field(default_factory=dict)


class EmbeddingGenerateRequest(BaseModel):
    """Request to generate embeddings for explicit items or persisted document records."""

    items: list[EmbeddingGenerateItem] = Field(default_factory=list)
    document_id: str | None = None
    content_types: list[ContentType] = Field(default_factory=lambda: ["chunk", "claim", "evidence"])
    model_id: str | None = None
    index_to_qdrant: bool = Field(default=True)


class EmbeddingRecordSchema(BaseModel):
    """Persisted embedding metadata record."""

    embedding_id: str
    record_id: str
    content_type: str
    document_id: str
    chunk_id: str | None = None
    original_text: str
    language: str
    domain: str | None = None
    source_type: str
    validation_status: str
    model_id: str
    model_version: str
    embedding_dimension: int
    vector_status: str
    provenance: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class EmbeddingGenerateResponse(BaseModel):
    """Result of embedding generation and Qdrant indexing."""

    model_id: str
    model_version: str
    embedding_dimension: int
    total_requested: int
    newly_created: int
    duplicates_skipped: int
    indexed_to_qdrant: int
    records: list[EmbeddingRecordSchema]
