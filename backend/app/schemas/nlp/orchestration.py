"""Pydantic schemas for Sprint 8A Multi-Agent Orchestration & Decision Intelligence."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

OrchestrationStatus = Literal[
    "running",
    "awaiting_human_approval",
    "completed",
    "partially_completed",
    "rejected",
    "cancelled",
    "failed",
]


class StructuredAgentRef(BaseModel):
    """Typed artifact reference exchanged between agents (never raw unvalidated text)."""

    artifact_type: str
    artifact_id: str
    version: str = "v1"
    validation_status: str = "unvalidated"
    source_type: str = "extracted"
    summary: str = ""


class AgentExecutionLogSchema(BaseModel):
    log_id: str
    run_id: str
    agent_name: str
    step_order: int
    status: Literal["completed", "skipped", "failed"]
    retry_count: int = 0
    duration_ms: float = 0.0
    input_refs: dict[str, Any] = Field(default_factory=dict)
    output_refs: dict[str, Any] = Field(default_factory=dict)
    validation_status: str = "unvalidated"
    notes: str = ""


class OrchestrationState(BaseModel):
    """Typed Pydantic state flowing through the LangGraph orchestration pipeline."""

    run_id: str
    tenant_id: str = "default_tenant"
    project_id: str = "default_project"
    workflow_version: str = "orch-langgraph-8a-v1.0"
    problem_statement: str
    issue_id: str | None = None
    country: str = "Indonesia"
    province: str | None = None
    regency: str | None = None
    domains: list[str] = Field(default_factory=list)
    document_texts: list[str] = Field(default_factory=list)
    budget: float | None = None
    require_human_approval: bool = False
    use_local_llm: bool = False
    idempotency_key: str | None = None

    # Structured outputs exchanged by the 10 agents
    research_queries: list[str] = Field(default_factory=list)
    document_ids: list[str] = Field(default_factory=list)
    kg_node_ids: list[str] = Field(default_factory=list)
    root_cause_analysis_id: str | None = None
    system_thinking_analysis_id: str | None = None
    alignment_analysis_id: str | None = None
    intervention_analysis_id: str | None = None
    program_match_analysis_id: str | None = None
    portfolio_analysis_id: str | None = None

    artifact_refs: list[StructuredAgentRef] = Field(default_factory=list)
    evidence_validation_warnings: list[str] = Field(default_factory=list)
    evaluation_summary: dict[str, Any] = Field(default_factory=dict)
    execution_logs: list[AgentExecutionLogSchema] = Field(default_factory=list)
    completed_nodes: list[str] = Field(default_factory=list)
    failed_nodes: list[str] = Field(default_factory=list)
    blocked_nodes: list[str] = Field(default_factory=list)
    pending_reviews: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    status: OrchestrationStatus = "running"
    current_step: str = "research_agent"


class OrchestrationRunRequest(BaseModel):
    problem_statement: str = Field(..., min_length=3, max_length=2000)
    tenant_id: str = Field(default="default_tenant", min_length=1, max_length=64)
    project_id: str = Field(default="default_project", min_length=1, max_length=64)
    issue_id: str | None = Field(default=None, max_length=64)
    country: str = Field(default="Indonesia", max_length=128)
    province: str | None = Field(default=None, max_length=128)
    regency: str | None = Field(default=None, max_length=128)
    domains: list[str] = Field(default_factory=list)
    document_texts: list[str] = Field(default_factory=list)
    budget: float | None = Field(default=None, ge=0.0)
    require_human_approval: bool = Field(default=False)
    use_local_llm: bool = Field(default=False)
    max_retries: int = Field(default=1, ge=0, le=3)
    idempotency_key: str | None = Field(default=None, max_length=128)
    created_by: str = Field(default="analyst", max_length=128)


class OrchestrationApprovalRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    notes: str | None = Field(default=None, max_length=1000)


class OrchestrationApprovalSchema(BaseModel):
    approval_id: str
    run_id: str
    reviewer_id: str
    decision: str
    notes: str | None = None
    created_at: datetime


class AgentDefinitionSchema(BaseModel):
    agent_name: str
    role: str
    description: str
    tools: list[str]
    order: int


class ToolDefinitionSchema(BaseModel):
    tool_name: str
    domain_sprint: str
    description: str
    input_schema: str
    output_schema: str


class OrchestrationRunResponse(BaseModel):
    run_id: str
    workflow_version: str
    status: OrchestrationStatus
    current_step: str
    approval_status: str
    state: OrchestrationState
    created_at: datetime


class OrchestrationRunSummary(BaseModel):
    run_id: str
    problem_statement: str
    status: str
    approval_status: str
    workflow_version: str
    created_at: datetime


class PaginatedOrchestrationRunsResponse(BaseModel):
    items: list[OrchestrationRunSummary]
    total: int
    page: int
    page_size: int
