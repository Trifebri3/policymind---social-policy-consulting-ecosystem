"""Pydantic schemas for Sprint 3F Query Processing, Retrieval, Reranking, and Index Admin."""

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.nlp.embedding import ContentType

QueryIntent = Literal[
    "factual_lookup",
    "statistical_lookup",
    "policy_lookup",
    "causal_research",
    "comparison",
    "intervention_research",
    "general_exploration",
]


class ProcessedQuery(BaseModel):
    """Normalized and analyzed user query preserving original_query."""

    original_query: str
    normalized_query: str
    language: str
    intent: QueryIntent
    keywords: list[str] = Field(default_factory=list)
    expanded_queries: list[str] = Field(default_factory=list)


class RetrievalFilters(BaseModel):
    """Governance-aware and provenance-aware retrieval filters."""

    domains: list[str] | None = None
    languages: list[str] | None = None
    content_types: list[ContentType] | None = None
    validation_status: list[str] | None = None
    source_type: list[str] | None = None
    geographic_scope: str | None = None
    document_id: str | None = None
    include_synthetic: bool = Field(default=False)
    include_unvalidated: bool = Field(default=False)


class RetrievalOptions(BaseModel):
    """Switches for unified retrieval pipeline."""

    semantic: bool = Field(default=True)
    keyword: bool = Field(default=True)
    rerank: bool = Field(default=False)
    rrf_k: int = Field(default=60, ge=1, le=500)


class SemanticSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    language: str | None = None
    content_types: list[ContentType] | None = None
    filters: RetrievalFilters = Field(default_factory=RetrievalFilters)
    model_id: str | None = None
    top_k: int = Field(default=10, ge=1, le=100)


class KeywordSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    language: str | None = None
    content_types: list[ContentType] | None = None
    filters: RetrievalFilters = Field(default_factory=RetrievalFilters)
    top_k: int = Field(default=10, ge=1, le=100)


class HybridSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    language: str | None = None
    content_types: list[ContentType] | None = None
    filters: RetrievalFilters = Field(default_factory=RetrievalFilters)
    model_id: str | None = None
    rrf_k: int = Field(default=60, ge=1, le=500)
    top_k: int = Field(default=10, ge=1, le=100)


class RerankCandidate(BaseModel):
    record_id: str
    content_type: str
    document_id: str
    chunk_id: str | None = None
    content: str
    initial_rank: int = 1
    initial_score: float = 0.0
    language: str = "unknown"
    domain: str | None = None
    source_type: str = "uploaded_document"
    validation_status: str = "unvalidated"
    provenance: dict[str, Any] = Field(default_factory=dict)


class RerankRequest(BaseModel):
    query: str = Field(..., min_length=1)
    candidates: list[RerankCandidate]
    top_k: int = Field(default=10, ge=1, le=100)


class UnifiedSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    language: str | None = None
    content_types: list[ContentType] | None = None
    filters: RetrievalFilters = Field(default_factory=RetrievalFilters)
    retrieval: RetrievalOptions = Field(default_factory=RetrievalOptions)
    model_id: str | None = None
    top_k: int = Field(default=10, ge=1, le=100)


class RetrievalResultItem(BaseModel):
    """Grounded retrieval result with full provenance and non-probabilistic score note."""

    record_id: str
    content_type: str
    document_id: str
    chunk_id: str | None = None
    content: str
    rank: int
    score: float
    similarity_score: float | None = None
    bm25_score: float | None = None
    rrf_score: float | None = None
    rerank_score: float | None = None
    dense_rank: int | None = None
    sparse_rank: int | None = None
    retrieval_source: str
    language: str
    domain: str | None = None
    source_type: str
    validation_status: str
    provenance: dict[str, Any] = Field(default_factory=dict)
    score_note: str = Field(
        default="Retrieval scores measure representational/lexical similarity, not factual truth."
    )


class RetrievalSearchResponse(BaseModel):
    query: str
    processed_query: ProcessedQuery
    retrieval_method: str
    total_candidates: int
    results: list[RetrievalResultItem]
    warnings: list[str] = Field(default_factory=list)
    latency_ms: float


class IndexStatisticsResponse(BaseModel):
    collection_name: str
    total_relational_embeddings: int
    qdrant_connected: bool
    qdrant_points_count: int | None = None
    vector_dimension: int | None = None
    by_content_type: dict[str, int] = Field(default_factory=dict)
    by_validation_status: dict[str, int] = Field(default_factory=dict)


class IndexRebuildRequest(BaseModel):
    model_id: str | None = None
    recreate_collection: bool = Field(default=True)


class IndexRebuildResponse(BaseModel):
    status: str
    collection_name: str
    model_id: str
    embedding_dimension: int
    reindexed_count: int
