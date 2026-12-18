"""Pydantic schemas for Sprint 7B Program Portfolio Optimization Engine."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

SolverStatus = Literal["optimal", "feasible", "infeasible", "unknown", "model_invalid"]
ConstraintImportance = Literal["hard", "soft"]
ScenarioType = Literal["baseline", "optimistic", "conservative", "custom"]
PortfolioReviewDecision = Literal["approved", "rejected", "needs_revision", "needs_more_evidence"]


class ContributionCellInput(BaseModel):
    program_id: str = Field(..., min_length=1, max_length=64)
    issue_id: str = Field(..., min_length=1, max_length=64)
    contribution_value: float | None = Field(default=None, ge=0.0, le=1.0)
    evidence_ids: list[str] = Field(default_factory=list)
    assessment_method: str = Field(default="expert_assessment", max_length=64)
    assessment_rationale: str = ""
    validation_status: Literal["unvalidated", "reviewed", "verified"] = "unvalidated"
    reviewer_id: str | None = None


class PortfolioConstraintSpec(BaseModel):
    constraint_id: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=255)
    constraint_type: Literal[
        "budget",
        "dependency",
        "mutual_exclusion",
        "min_issue_coverage",
        "geographic",
        "domain",
        "capacity",
    ]
    importance: ConstraintImportance = "hard"
    program_ids: list[str] = Field(default_factory=list)
    issue_id: str | None = None
    target_value: float | None = None
    source_policy_or_decision: str = ""
    validation_status: str = "unvalidated"
    explanation: str = ""


class ObjectiveConfig(BaseModel):
    mode: Literal["maximum_coverage", "multi_objective"] = "maximum_coverage"
    coverage_weight: float = Field(default=1.0, ge=0.0)
    budget_efficiency_weight: float = Field(default=0.0, ge=0.0)
    diversification_weight: float = Field(default=0.0, ge=0.0)
    risk_penalty_weight: float = Field(default=0.0, ge=0.0)


class PortfolioAnalyzeRequest(BaseModel):
    name: str = Field(default="Portfolio Optimization Analysis", min_length=1, max_length=255)
    budget: float = Field(..., ge=0.0)
    currency: str = Field(default="IDR", max_length=16)
    program_ids: list[str] = Field(..., min_length=1)
    program_costs: dict[str, float | None] = Field(default_factory=dict)
    issue_priorities: dict[str, float] = Field(..., min_length=1)
    contributions: list[ContributionCellInput] = Field(default_factory=list)
    constraints: list[PortfolioConstraintSpec] = Field(default_factory=list)
    objective_config: ObjectiveConfig = Field(default_factory=ObjectiveConfig)
    allow_unvalidated_contributions: bool = Field(default=False)
    time_limit_seconds: float = Field(default=5.0, ge=0.001, le=60.0)
    created_by: str = Field(default="analyst", max_length=128)


class PortfolioScenarioCreateRequest(BaseModel):
    analysis_id: str | None = None
    name: str = Field(..., min_length=1, max_length=255)
    scenario_type: ScenarioType = "custom"
    description: str = ""
    budget: float = Field(..., ge=0.0)
    issue_weights: dict[str, float] = Field(default_factory=dict)
    contributions: list[ContributionCellInput] = Field(default_factory=list)
    program_costs: dict[str, float | None] = Field(default_factory=dict)
    constraints: list[PortfolioConstraintSpec] = Field(default_factory=list)
    objective_config: ObjectiveConfig = Field(default_factory=ObjectiveConfig)
    assumptions: list[str] = Field(default_factory=list)
    created_by: str = Field(default="analyst", max_length=128)


class PortfolioScenarioSchema(BaseModel):
    scenario_id: str
    analysis_id: str | None = None
    name: str
    scenario_type: ScenarioType
    description: str
    budget: float
    issue_weights: dict[str, float]
    program_costs: dict[str, float | None]
    constraints: list[PortfolioConstraintSpec]
    objective_config: ObjectiveConfig
    assumptions: list[str]
    version: int
    created_at: datetime


class OptimizeRequest(BaseModel):
    analysis_id: str = Field(..., min_length=1, max_length=64)
    scenario_id: str | None = None
    time_limit_seconds: float = Field(default=5.0, ge=0.001, le=60.0)


class SelectedProgramExplain(BaseModel):
    program_id: str
    program_name: str
    cost: float
    selection_reason: str
    issue_contributions: dict[str, float]


class UnselectedProgramExplain(BaseModel):
    program_id: str
    program_name: str
    cost: float | None
    exclusion_reason: str


class ConstraintStatusItem(BaseModel):
    constraint_id: str
    name: str
    constraint_type: str
    importance: str
    satisfied: bool
    binding: bool
    detail: str


class InfeasibilityDiagnostics(BaseModel):
    is_infeasible: bool
    is_timeout: bool = False
    reasons: list[str] = Field(default_factory=list)
    conflicting_constraint_ids: list[str] = Field(default_factory=list)
    excluded_missing_cost_programs: list[str] = Field(default_factory=list)
    excluded_missing_contribution_programs: list[str] = Field(default_factory=list)


class PortfolioSolutionSchema(BaseModel):
    solution_id: str
    analysis_id: str
    scenario_id: str | None = None
    solver_name: str
    solver_version: str
    solver_status: SolverStatus
    objective_value: float | None = None
    best_bound: float | None = None
    runtime_ms: float
    scaling_factor: int = 1000
    total_cost: float = 0.0
    budget_limit: float
    selected_programs: list[SelectedProgramExplain] = Field(default_factory=list)
    unselected_programs: list[UnselectedProgramExplain] = Field(default_factory=list)
    issue_coverage: dict[str, float] = Field(default_factory=dict)
    uncovered_issues: list[str] = Field(default_factory=list)
    constraint_statuses: list[ConstraintStatusItem] = Field(default_factory=list)
    diagnostics: InfeasibilityDiagnostics
    validation_status: str = "unvalidated"
    review_status: str = "pending"
    created_at: datetime


class ScenarioCompareRequest(BaseModel):
    scenario_ids: list[str] = Field(..., min_length=2)
    analysis_id: str = Field(..., min_length=1, max_length=64)


class SensitivityRequest(BaseModel):
    analysis_id: str = Field(..., min_length=1, max_length=64)
    budget_multipliers: list[float] = Field(default_factory=lambda: [0.5, 1.0, 1.5])
    cost_multipliers: list[float] = Field(default_factory=lambda: [1.0, 1.2])


class PortfolioReviewRequest(BaseModel):
    decision: PortfolioReviewDecision
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    reviewer_notes: str | None = Field(default=None, max_length=1000)
    validation_status: Literal["unvalidated", "reviewed", "verified"] = "unvalidated"


class PortfolioReviewSchema(BaseModel):
    review_id: str
    solution_id: str
    reviewer_id: str
    decision: str
    previous_status: str
    new_status: str
    reviewer_notes: str | None = None
    created_at: datetime


class PortfolioReportSchema(BaseModel):
    analysis_id: str
    name: str
    budget: float
    currency: str
    solution: PortfolioSolutionSchema
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    model_version: str
    created_at: datetime


class PortfolioAnalysisSummary(BaseModel):
    analysis_id: str
    name: str
    budget: float
    currency: str
    model_version: str
    validation_status: str
    created_at: datetime


class PaginatedPortfolioAnalysesResponse(BaseModel):
    items: list[PortfolioAnalysisSummary]
    total: int
    page: int
    page_size: int
