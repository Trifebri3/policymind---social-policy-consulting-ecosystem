"""Pydantic schemas for Sprint 5B System Thinking & Causal Loop Analysis Engine."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

VariableType = Literal["stock_like", "flow_like", "auxiliary", "parameter", "unknown"]
RelationshipEpistemicType = Literal[
    "reported_causal_claim",
    "causal_hypothesis",
    "expert_validated",
    "association_only",
    "unknown",
]
PolarityType = Literal["positive", "negative", "unknown"]
LoopType = Literal["reinforcing", "balancing", "unclassified"]
DelayStatus = Literal["known", "estimated", "unknown"]
DelayUnit = Literal["day", "week", "month", "year"]
SystemValidationStatus = Literal[
    "draft",
    "pending_review",
    "reviewed",
    "expert_validated",
    "needs_revision",
    "rejected",
]


class SystemThinkingAnalyzeRequest(BaseModel):
    target_issue_id: str | None = Field(default=None, max_length=64)
    target_issue_query: str | None = Field(default=None, max_length=512)
    root_cause_analysis_id: str | None = Field(default=None, max_length=64)
    geographic_scope: str | None = Field(default=None, max_length=255)
    temporal_scope: str | None = Field(default=None, max_length=128)
    domain_filters: list[str] | None = None
    max_hops: int = Field(default=4, ge=1, le=6)
    max_loop_length: int = Field(default=6, ge=2, le=10)
    max_loops: int = Field(default=100, ge=1, le=500)
    max_graph_nodes: int = Field(default=500, ge=10, le=2000)
    query_timeout_seconds: float = Field(default=5.0, ge=0.1, le=60.0)
    include_unreviewed: bool = Field(default=False)
    include_associations: bool = Field(default=True)
    created_by: str = Field(default="analyst", max_length=128)

    @model_validator(mode="after")
    def _require_target(self) -> "SystemThinkingAnalyzeRequest":
        has_id = bool(self.target_issue_id and self.target_issue_id.strip())
        has_q = bool(self.target_issue_query and self.target_issue_query.strip())
        has_rca = bool(self.root_cause_analysis_id and self.root_cause_analysis_id.strip())
        if not (has_id or has_q or has_rca):
            raise ValueError(
                "One of target_issue_id, target_issue_query, or root_cause_analysis_id must be provided."
            )
        return self


class VariableExtractRequest(BaseModel):
    analysis_id: str | None = Field(default=None, max_length=64)
    texts: list[str] = Field(default_factory=list)
    domain: str | None = Field(default=None, max_length=64)
    geographic_scope: str | None = Field(default=None, max_length=255)
    temporal_scope: str | None = Field(default=None, max_length=128)
    include_graph_nodes: bool = Field(default=True)
    max_hops: int = Field(default=4, ge=1, le=6)
    target_issue_id: str | None = Field(default=None, max_length=64)


class LoopDetectRequest(BaseModel):
    analysis_id: str = Field(..., min_length=1, max_length=64)
    max_loop_length: int = Field(default=6, ge=2, le=10)
    max_loops: int = Field(default=100, ge=1, le=500)
    query_timeout_seconds: float = Field(default=5.0, ge=0.1, le=60.0)


class VariableAliasSchema(BaseModel):
    alias_id: str
    variable_id: str
    alias_text: str
    matching_method: str
    similarity_score: float | None = None
    approved_by: str | None = None


class SystemVariableSchema(BaseModel):
    variable_id: str
    analysis_id: str
    version_number: int = 1
    canonical_name: str
    display_name: str
    description: str = ""
    variable_type: VariableType = "unknown"
    domain: str | None = None
    unit: str | None = None
    geographic_scope: str | None = None
    temporal_scope: str | None = None
    source_claim_ids: list[str] = Field(default_factory=list)
    source_evidence_ids: list[str] = Field(default_factory=list)
    source_node_ids: list[str] = Field(default_factory=list)
    aliases: list[VariableAliasSchema] = Field(default_factory=list)
    extraction_method: str = "rule_based"
    source_type: str = "extracted"
    validation_status: SystemValidationStatus = "draft"
    review_status: str = "pending_review"


class DelayAssessmentSchema(BaseModel):
    delay_id: str
    relationship_id: str
    delay_status: DelayStatus = "unknown"
    delay_value: float | None = None
    delay_unit: DelayUnit | None = None
    delay_source_id: str | None = None
    delay_rationale: str = ""
    validation_status: SystemValidationStatus = "draft"


class CausalRelationshipSchema(BaseModel):
    relationship_id: str
    analysis_id: str
    version_number: int = 1
    source_variable_id: str
    target_variable_id: str
    relationship_type: RelationshipEpistemicType = "unknown"
    polarity: PolarityType = "unknown"
    polarity_rationale: str = ""
    mechanism_description: str = ""
    delay: DelayAssessmentSchema
    claim_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    contradicting_evidence_ids: list[str] = Field(default_factory=list)
    source_document_ids: list[str] = Field(default_factory=list)
    source_spans: list[dict[str, Any]] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    extraction_method: str = "rule_based"
    algorithm_version: str
    source_type: str = "extracted"
    validation_status: SystemValidationStatus = "draft"
    review_status: str = "pending_review"


class FeedbackLoopSchema(BaseModel):
    loop_id: str
    analysis_id: str
    version_number: int = 1
    name: str
    loop_type: LoopType = "unclassified"
    variable_ids: list[str]
    relationship_ids: list[str]
    negative_edge_count: int = 0
    has_unknown_polarity: bool = False
    has_association_only: bool = False
    evidence_ids: list[str] = Field(default_factory=list)
    evidence_coverage: Literal["full", "partial", "none"] = "none"
    explanation: str = ""
    validation_status: SystemValidationStatus = "draft"
    review_status: str = "pending_review"


class UncertaintyFindingSchema(BaseModel):
    finding_id: str
    category: str
    description: str
    affected_ids: list[str] = Field(default_factory=list)


class SystemAssumptionSchema(BaseModel):
    assumption_id: str
    category: str
    description: str
    affected_ids: list[str] = Field(default_factory=list)


class CytoscapeNodeData(BaseModel):
    data: dict[str, Any]


class CytoscapeEdgeData(BaseModel):
    data: dict[str, Any]


class CytoscapeDiagramResponse(BaseModel):
    analysis_id: str
    version_number: int = 1
    nodes: list[CytoscapeNodeData] = Field(default_factory=list)
    edges: list[CytoscapeEdgeData] = Field(default_factory=list)
    loops: list[dict[str, Any]] = Field(default_factory=list)
    legend: dict[str, Any] = Field(default_factory=dict)


class SystemThinkingReportSchema(BaseModel):
    analysis_id: str
    version_number: int = 1
    model_nature: str = (
        "Qualitative conceptual Causal Loop Diagram (CLD); not a quantitative System Dynamics simulation."
    )
    target_issue: dict[str, Any]
    context: dict[str, Any] = Field(default_factory=dict)
    variables: list[SystemVariableSchema] = Field(default_factory=list)
    relationships: list[CausalRelationshipSchema] = Field(default_factory=list)
    reinforcing_loops: list[FeedbackLoopSchema] = Field(default_factory=list)
    balancing_loops: list[FeedbackLoopSchema] = Field(default_factory=list)
    unclassified_loops: list[FeedbackLoopSchema] = Field(default_factory=list)
    delay_assessments: list[DelayAssessmentSchema] = Field(default_factory=list)
    uncertainty_findings: list[UncertaintyFindingSchema] = Field(default_factory=list)
    assumptions: list[SystemAssumptionSchema] = Field(default_factory=list)
    epistemic_separation: dict[str, list[str]] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)
    algorithm_version: str
    configuration_snapshot: dict[str, Any] = Field(default_factory=dict)
    execution_ms: float = 0.0
    created_at: datetime


class SystemThinkingAnalysisSummary(BaseModel):
    analysis_id: str
    target_issue_id: str | None = None
    target_issue_name: str
    version_number: int
    analysis_status: str
    validation_status: str
    review_status: str
    algorithm_version: str
    created_at: datetime


class PaginatedSystemAnalysesResponse(BaseModel):
    items: list[SystemThinkingAnalysisSummary]
    total: int
    page: int
    page_size: int


class PaginatedVariablesResponse(BaseModel):
    items: list[SystemVariableSchema]
    total: int
    page: int
    page_size: int


class PaginatedRelationshipsResponse(BaseModel):
    items: list[CausalRelationshipSchema]
    total: int
    page: int
    page_size: int


class PaginatedLoopsResponse(BaseModel):
    items: list[FeedbackLoopSchema]
    total: int
    page: int
    page_size: int


class VariableReviewRequest(BaseModel):
    decision: SystemValidationStatus
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    reviewer_notes: str | None = Field(default=None, max_length=1000)
    display_name: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    variable_type: VariableType | None = None


class RelationshipReviewRequest(BaseModel):
    decision: SystemValidationStatus
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    reviewer_notes: str | None = Field(default=None, max_length=1000)
    polarity: PolarityType | None = None
    relationship_type: RelationshipEpistemicType | None = None
    mechanism_description: str | None = Field(default=None, max_length=1000)
    delay_status: DelayStatus | None = None
    delay_value: float | None = Field(default=None, ge=0.0)
    delay_unit: DelayUnit | None = None
    delay_rationale: str | None = Field(default=None, max_length=500)


class LoopReviewRequest(BaseModel):
    decision: SystemValidationStatus
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    reviewer_notes: str | None = Field(default=None, max_length=1000)
    name: str | None = Field(default=None, max_length=255)
    loop_type: LoopType | None = None


class SystemValidationSchema(BaseModel):
    validation_id: str
    analysis_id: str
    target_type: str
    target_id: str
    version_number: int
    reviewer_id: str
    decision: str
    previous_state: dict[str, Any]
    new_state: dict[str, Any]
    reviewer_notes: str | None = None
    created_at: datetime


class ModelVersionCreateRequest(BaseModel):
    created_by: str = Field(default="analyst", max_length=128)
    change_summary: str = Field(..., min_length=1, max_length=1000)


class SystemModelVersionSchema(BaseModel):
    version_id: str
    analysis_id: str
    version_number: int
    change_summary: str
    created_by: str
    created_at: datetime
