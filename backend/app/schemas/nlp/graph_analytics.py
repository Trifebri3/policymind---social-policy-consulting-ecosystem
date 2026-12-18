"""Pydantic schemas for Sprint 4B Centrality, Community Detection, and Exploration."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.schemas.nlp.graph_traversal import GraphFilterSpec


class ProjectionScope(BaseModel):
    """Controlled subgraph projection parameters."""

    domain: str | None = None
    validation_status: list[str] | None = None
    source_type: list[str] | None = None
    node_types: list[str] | None = None
    relationship_types: list[str] | None = None
    directed: bool = Field(default=True)
    mode: Literal["decision_support", "exploration"] = Field(default="decision_support")


class CentralityRequest(BaseModel):
    scope: ProjectionScope = Field(default_factory=ProjectionScope)
    algorithms: list[Literal["degree", "betweenness", "closeness", "pagerank"]] = Field(
        default_factory=lambda: ["degree", "betweenness", "closeness", "pagerank"]
    )
    top_k: int = Field(default=25, ge=1, le=200)


class NodeCentralityScores(BaseModel):
    node_id: str
    canonical_name: str
    node_type: str
    degree: float | None = None
    betweenness: float | None = None
    closeness: float | None = None
    pagerank: float | None = None


class CentralityResponse(BaseModel):
    backend: str
    directed: bool
    node_count: int
    edge_count: int
    algorithm_version: str
    results: list[NodeCentralityScores]
    execution_ms: float
    interpretation_note: str = Field(
        default="Centrality is a structural graph metric, not proof of causal importance or policy priority."
    )


class CommunityRequest(BaseModel):
    scope: ProjectionScope = Field(default_factory=ProjectionScope)
    algorithm: Literal["louvain", "leiden", "label_propagation"] = Field(default="louvain")
    resolution: float = Field(default=1.0, gt=0.0, le=10.0)
    random_seed: int = Field(default=42, ge=0)
    include_isolated_nodes: bool = Field(default=False)


class CommunitySchema(BaseModel):
    community_id: str
    auto_suggested_label: str
    member_node_ids: list[str]
    node_count: int
    internal_relationship_count: int
    external_relationship_count: int


class CommunityResponse(BaseModel):
    algorithm: str
    fallback_used: bool = False
    modularity: float | None = None
    community_count: int
    communities: list[CommunitySchema]
    configuration: dict[str, Any]
    executed_at: datetime
    execution_ms: float
    warnings: list[str] = Field(default_factory=list)


class GraphExploreRequest(BaseModel):
    filters: GraphFilterSpec = Field(default_factory=GraphFilterSpec)
    limit: int = Field(default=50, ge=1, le=200)


class GraphExploreResponse(BaseModel):
    mode: str
    node_count: int
    relationship_count: int
    nodes: list[GraphNodeSchema]
    relationships: list[GraphRelationshipSchema]
    execution_ms: float


class AnalyticsOverviewResponse(BaseModel):
    node_count: int
    relationship_count: int
    nodes_by_type: dict[str, int] = Field(default_factory=dict)
    relationships_by_type: dict[str, int] = Field(default_factory=dict)
    approved_relationships_count: int = 0
    with_evidence_count: int = 0
    connected_components_count: int = 0
