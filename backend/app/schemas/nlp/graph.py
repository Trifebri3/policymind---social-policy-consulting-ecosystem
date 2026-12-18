"""Pydantic schemas for Sprint 4A Knowledge Graph nodes, relationships, and controlled queries."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class GraphNodeSchema(BaseModel):
    """Knowledge Graph node projected from authoritative PostgreSQL/SQLite records."""

    id: str
    canonical_name: str
    description: str | None = None
    node_type: str
    domain: str | None = None
    source_type: str = Field(default="extracted")
    validation_status: str = Field(default="unvalidated")
    verification_status: str = Field(default="unverified")
    publication_status: str = Field(default="published")
    created_at: datetime | None = None
    updated_at: datetime | None = None


class GraphRelationshipSchema(BaseModel):
    """Knowledge Graph directed relationship with mandatory provenance."""

    relationship_id: str
    source_node_id: str
    target_node_id: str
    relationship_type: str
    evidence_id: str | None = None
    document_id: str
    claim_id: str | None = None
    source_quote: str | None = None
    causal_status: str = Field(default="association")
    validation_status: str = Field(default="unvalidated")
    verification_status: str = Field(default="unverified")
    temporal_scope: str | None = None
    geographic_scope: str | None = None
    extraction_method: str = Field(default="rule_based")
    algorithm_version: str = Field(default="1.0.0")
    reviewer_id: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class GraphNeighborhoodResponse(BaseModel):
    center_node: GraphNodeSchema
    neighbors: list[GraphNodeSchema]
    relationships: list[GraphRelationshipSchema]


class ControlledGraphQueryRequest(BaseModel):
    """Predefined, parameterized graph query (never arbitrary Cypher)."""

    query_type: Literal[
        "factors_for_node",
        "impacts_of_node",
        "evidence_for_node",
        "nodes_by_type",
    ]
    node_id: str | None = None
    node_type: str | None = None
    validation_status: str | None = Field(default="approved")
    limit: int = Field(default=25, ge=1, le=200)


class ControlledGraphQueryResponse(BaseModel):
    query_type: str
    nodes: list[GraphNodeSchema] = Field(default_factory=list)
    relationships: list[GraphRelationshipSchema] = Field(default_factory=list)
    note: str = Field(
        default="Graph connectivity reflects documented relationships and does not imply proven causal truth."
    )


class GraphStatisticsResponse(BaseModel):
    backend: str
    connected: bool
    node_count: int
    relationship_count: int
    nodes_by_type: dict[str, int] = Field(default_factory=dict)
    relationships_by_type: dict[str, int] = Field(default_factory=dict)


class PaginatedGraphNodesResponse(BaseModel):
    items: list[GraphNodeSchema]
    total: int
    page: int
    page_size: int


class PaginatedGraphRelationshipsResponse(BaseModel):
    items: list[GraphRelationshipSchema]
    total: int
    page: int
    page_size: int
