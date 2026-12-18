"""Pydantic schemas for Sprint 8C Evaluation, Reliability & Benchmarking Engine."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

GroundingStatus = Literal[
    "supported",
    "partially_supported",
    "unsupported",
    "contradicted",
    "not_assessed",
]

ReliabilityScenario = Literal[
    "timeout",
    "retry",
    "db_failure",
    "model_unavailable",
    "invalid_structured_output",
    "checkpoint_recovery",
    "workflow_cancellation",
    "concurrent_execution",
    "partial_failure",
]


class EvaluationSuiteCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    domain: str = Field(..., min_length=2, max_length=64)
    description: str = ""
    evaluator_names: list[str] = Field(default_factory=list)
    version: str = "v1.0"
    tenant_id: str = "default_tenant"
    created_by: str = "analyst"


class EvaluationSuiteSchema(BaseModel):
    suite_id: str
    tenant_id: str
    name: str
    domain: str
    description: str
    evaluator_names: list[str]
    version: str
    created_by: str
    created_at: datetime


class EvaluationRunCreateRequest(BaseModel):
    suite_id: str
    tenant_id: str = "default_tenant"
    workflow_run_id: str | None = None
    dataset_version: str = "1.0.0"
    model_version: str = "deterministic-v1"
    workflow_version: str = "orch-langgraph-8a-v1.0"
    knowledge_snapshot: str = "kb-snap-0"
    graph_snapshot: str = "kg-snap-0"
    random_seed: int | None = 42
    configuration: dict[str, Any] = Field(default_factory=dict)
    samples: list[dict[str, Any]] = Field(default_factory=list)


class EvaluationMetricSchema(BaseModel):
    metric_id: str
    run_id: str
    evaluator_name: str
    metric_name: str
    metric_value: float
    unit: str = "score"
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvaluationRunSchema(BaseModel):
    run_id: str
    suite_id: str
    tenant_id: str
    dataset_version: str
    model_version: str
    agent_versions: dict[str, str] = Field(default_factory=dict)
    prompt_versions: dict[str, str] = Field(default_factory=dict)
    tool_versions: dict[str, str] = Field(default_factory=dict)
    workflow_version: str
    knowledge_snapshot: str
    graph_snapshot: str
    configuration: dict[str, Any] = Field(default_factory=dict)
    random_seed: int | None = None
    execution_status: str
    started_at: datetime
    completed_at: datetime | None = None
    report_id: str | None = None
    metrics: list[EvaluationMetricSchema] = Field(default_factory=list)


class GroundingCheckItem(BaseModel):
    statement_id: str
    statement_text: str
    cited_document_id: str | None = None
    cited_page: int | None = None
    cited_quote: str | None = None
    status: GroundingStatus
    reason: str
    is_synthetic_source: bool = False


class GroundingEvaluationRequest(BaseModel):
    tenant_id: str = "default_tenant"
    workflow_run_id: str | None = None
    statements: list[dict[str, Any]] = Field(default_factory=list)


class GroundingEvaluationSchema(BaseModel):
    grounding_id: str
    tenant_id: str
    workflow_run_id: str | None = None
    overall_status: GroundingStatus
    supported_count: int = 0
    partially_supported_count: int = 0
    unsupported_count: int = 0
    contradicted_count: int = 0
    not_assessed_count: int = 0
    findings: list[GroundingCheckItem] = Field(default_factory=list)
    created_at: datetime


class ConsistencyCheckItem(BaseModel):
    dimension: str
    consistent: bool
    severity: Literal["info", "warning", "critical"] = "info"
    explanation: str
    references: list[str] = Field(default_factory=list)


class ConsistencyEvaluationRequest(BaseModel):
    tenant_id: str = "default_tenant"
    workflow_run_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class ConsistencyEvaluationSchema(BaseModel):
    consistency_id: str
    tenant_id: str
    workflow_run_id: str | None = None
    overall_consistent: bool
    checks: list[ConsistencyCheckItem] = Field(default_factory=list)
    created_at: datetime


class ReliabilityEvaluationRequest(BaseModel):
    tenant_id: str = "default_tenant"
    scenarios: list[ReliabilityScenario] = Field(
        default_factory=lambda: [
            "timeout",
            "retry",
            "db_failure",
            "model_unavailable",
            "invalid_structured_output",
            "checkpoint_recovery",
            "workflow_cancellation",
            "concurrent_execution",
            "partial_failure",
        ]
    )


class ReliabilityTestResultSchema(BaseModel):
    test_id: str
    scenario: str
    passed: bool
    graceful_degradation: bool
    false_success_prevented: bool
    details: dict[str, Any] = Field(default_factory=dict)


class ReliabilityEvaluationResponse(BaseModel):
    tenant_id: str
    total_scenarios: int
    passed_count: int
    results: list[ReliabilityTestResultSchema]


class BenchmarkRunRequest(BaseModel):
    benchmark_type: str = Field(..., min_length=2, max_length=64)
    tenant_id: str = "default_tenant"
    dataset_version: str = "1.0.0"
    model_version: str = "deterministic-v1"
    samples: list[dict[str, Any]] = Field(default_factory=list)


class AgentQualitySummarySchema(BaseModel):
    agent_name: str
    status: str
    metrics: dict[str, Any] = Field(default_factory=dict)
    notes: str = ""


class VersionComparisonSchema(BaseModel):
    comparison_id: str
    baseline_run_id: str
    candidate_run_id: str
    deltas: dict[str, float] = Field(default_factory=dict)
    created_at: datetime


class EvaluationReportSchema(BaseModel):
    report_id: str
    run_id: str
    tenant_id: str
    evaluation_scope: str
    system_version: str
    dataset_version: str
    methodology: str
    metric_definitions: dict[str, str] = Field(default_factory=dict)
    results: dict[str, Any] = Field(default_factory=dict)
    failure_cases: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    scientific_validation_note: str = (
        "Functional and deterministic benchmark tests verify system behavior; "
        "scientific validity requires expert-reviewed real-world ground truth."
    )
    expert_assessment: dict[str, Any] = Field(default_factory=dict)
    recommendations: list[str] = Field(default_factory=list)
    created_at: datetime
