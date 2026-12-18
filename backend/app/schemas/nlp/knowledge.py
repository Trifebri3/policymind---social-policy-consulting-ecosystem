"""Pydantic schemas for Sprint 4A Knowledge Base, Publishing, Audit, and Outbox."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

KnowledgeLayer = Literal[
    "raw_source",
    "extracted_candidate",
    "reviewed_knowledge",
    "trusted_knowledge",
]
PublicationStatus = Literal["draft", "eligible", "published", "rejected"]
SyncStatus = Literal["not_synced", "pending", "synced", "failed"]


class KnowledgeItemSchema(BaseModel):
    """Authoritative Knowledge Base item across the 4 knowledge layers."""

    knowledge_id: str
    source_record_id: str
    item_type: str
    canonical_name: str
    description: str | None = None
    domain: str | None = None
    knowledge_layer: KnowledgeLayer
    source_type: str
    extraction_status: str
    review_status: str
    verification_status: str
    publication_status: PublicationStatus
    synchronization_status: SyncStatus
    provenance: dict[str, Any] = Field(default_factory=dict)
    reviewer_id: str | None = None
    reviewed_at: datetime | None = None
    published_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class KnowledgePublishRequest(BaseModel):
    """Controlled request to publish reviewed knowledge into Trusted Knowledge (Neo4j + Qdrant)."""

    source_record_id: str = Field(..., min_length=1, max_length=64)
    item_type: Literal["entity", "relation", "claim", "issue", "program", "policy", "evidence", "document"]
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    canonical_name: str | None = None
    domain: str | None = None
    allow_hypothesis: bool = Field(default=True)
    sync_immediately: bool = Field(default=True)
    note: str | None = Field(default=None, max_length=500)


class KnowledgePublishResponse(BaseModel):
    """Result of publishing knowledge and triggering transactional outbox sync."""

    knowledge_item: KnowledgeItemSchema
    outbox_event_id: str
    synchronization_status: SyncStatus
    sync_error: str | None = None


class KnowledgeStatisticsResponse(BaseModel):
    """Counts across the 4 knowledge layers and item types."""

    by_layer: dict[str, int] = Field(default_factory=dict)
    by_item_type: dict[str, int] = Field(default_factory=dict)
    by_publication_status: dict[str, int] = Field(default_factory=dict)
    by_sync_status: dict[str, int] = Field(default_factory=dict)
    raw_documents_count: int = 0
    candidate_entities_count: int = 0
    candidate_relations_count: int = 0
    candidate_claims_count: int = 0


class ReviewQueueItem(BaseModel):
    record_id: str
    item_type: str
    summary: str
    review_status: str
    verification_status: str
    source_type: str
    created_at: datetime


class ReviewQueueResponse(BaseModel):
    items: list[ReviewQueueItem]
    total: int
    page: int
    page_size: int


class OutboxEventSchema(BaseModel):
    event_id: str
    event_type: str
    aggregate_id: str
    status: str
    retry_count: int
    max_retries: int
    last_error: str | None = None
    created_at: datetime
    processed_at: datetime | None = None


class SyncStatusResponse(BaseModel):
    counts_by_status: dict[str, int] = Field(default_factory=dict)
    events: list[OutboxEventSchema] = Field(default_factory=list)
