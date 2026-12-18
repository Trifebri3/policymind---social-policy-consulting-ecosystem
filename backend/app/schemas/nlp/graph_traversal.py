"""Pydantic schemas for Sprint 4B Bounded Graph Traversal & Multi-Hop Paths."""

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema


class GraphFilterSpec(BaseModel):
    """Governance and contextual filters enforced at service/database layer."""

    domains: list[str] | None = None
    geographic_scope: str | None = None
    temporal_scope: str | None = None
    node_types: list[str] | None = None
    relationship_types: list[str] | None = None
    validation_status: list[str] | None = None
    verification_status: list[str] | None = None
    source_type: list[str] | None = None
    has_evidence: bool | None = None
    mode: Literal["decision_support", "exploration"] = Field(default="decision_support")


class GraphTraverseRequest(BaseModel):
    """Bounded BFS/DFS traversal request."""

    start_node_id: str = Field(..., min_length=1, max_length=64)
    algorithm: Literal["bfs", "dfs"] = Field(default="bfs")
    max_hops: int = Field(default=2, ge=1, le=5)
    direction: Literal["outgoing", "incoming", "both"] = Field(default="both")
    filters: GraphFilterSpec = Field(default_factory=GraphFilterSpec)
    maximum_results: int = Field(default=50, ge=1, le=200)
    include_provenance: bool = Field(default=True)


class TraversedStep(BaseModel):
    hop: int
    node: GraphNodeSchema
    via_relationship: GraphRelationshipSchema | None = None
    traversed_direction: Literal["outgoing", "incoming", "root"]


class GraphTraverseResponse(BaseModel):
    start_node_id: str
    algorithm: str
    max_hops: int
    total_visited_nodes: int
    steps: list[TraversedStep]
    execution_ms: float
    interpretation_note: str = Field(
        default="Graph traversal shows structural connectivity, not proven causal validity."
    )


class GraphPathsRequest(BaseModel):
    """Bounded shortest-path or multi-hop path discovery between two nodes."""

    start_node_id: str = Field(..., min_length=1, max_length=64)
    end_node_id: str = Field(..., min_length=1, max_length=64)
    max_hops: int = Field(default=4, ge=1, le=6)
    shortest_only: bool = Field(default=False)
    filters: GraphFilterSpec = Field(default_factory=GraphFilterSpec)
    maximum_paths: int = Field(default=10, ge=1, le=50)


class MultiHopPathSchema(BaseModel):
    path_id: str
    start_node: GraphNodeSchema
    end_node: GraphNodeSchema
    ordered_nodes: list[GraphNodeSchema]
    ordered_relationships: list[GraphRelationshipSchema]
    path_length: int
    relationship_count: int
    evidence_references: list[str]
    evidence_coverage: float
    validation_coverage: float
    temporal_consistency: str
    geographic_consistency: str
    relationship_type_sequence: list[str]
    interpretation_note: str = Field(
        default="Path represents exploratory network connectivity, not confirmed causation."
    )


class GraphPathsResponse(BaseModel):
    start_node_id: str
    end_node_id: str
    paths_found: int
    paths: list[MultiHopPathSchema]
    execution_ms: float
