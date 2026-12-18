"""Pydantic schemas for Cytoscape.js-compatible Graph Visualization API."""

from typing import Any

from pydantic import BaseModel, Field


class CytoscapeNodeData(BaseModel):
    id: str
    label: str
    type: str
    domain: str | None = None
    validation_status: str
    source_type: str


class CytoscapeNode(BaseModel):
    data: CytoscapeNodeData


class CytoscapeEdgeData(BaseModel):
    id: str
    source: str
    target: str
    type: str
    validation_status: str
    causal_status: str
    has_evidence: bool
    evidence_id: str | None = None
    document_id: str


class CytoscapeEdge(BaseModel):
    data: CytoscapeEdgeData


class GraphVisualizationResponse(BaseModel):
    center_node_id: str
    nodes: list[CytoscapeNode]
    edges: list[CytoscapeEdge]
    provenance_summary: dict[str, Any] = Field(default_factory=dict)
