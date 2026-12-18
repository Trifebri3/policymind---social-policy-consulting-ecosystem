"""Pydantic schemas for Sprint 6B Intervention Design & Strategy Generation Engine."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

TimeHorizon = Literal["short_term", "medium_term", "long_term"]
FeasibilityDimension = Literal[
    "technical",
    "financial",
    "institutional",
    "social",
    "environmental",
    "operational",
]
FeasibilityStatus = Literal[
    "not_assessed",
    "insufficient_information",
    "low",
    "moderate",
    "high",
    "expert_reviewed",
]
RiskCategory = Literal[
    "financial",
    "operational",
    "institutional",
    "social",
    "environmental",
    "political_governance",
    "technology",
    "sustainability",
]
DependencyType = Literal[
    "requires",
    "precedes",
    "enables",
    "complements",
    "depends_on",
    "conflicts_with",
]
IndicatorLevel = Literal["input", "activity", "output", "outcome", "impact"]
InterventionReviewDecision = Literal["approved", "rejected", "needs_revision", "needs_more_evidence"]


class InterventionAnalyzeRequest(BaseModel):
    issue_id: str | None = Field(default=None, max_length=64)
    root_cause_analysis_id: str | None = Field(default=None, max_length=64)
    system_thinking_analysis_id: str | None = Field(default=None, max_length=64)
    alignment_analysis_id: str | None = Field(default=None, max_length=64)
    time_horizons: list[TimeHorizon] = Field(default_factory=lambda: ["short_term", "medium_term", "long_term"])
    geographic_scope: str | None = Field(default=None, max_length=255)
    include_unvalidated_causes: bool = Field(default=False)
    use_llm: bool = Field(default=False)
    created_by: str = Field(default="analyst", max_length=128)

    @model_validator(mode="after")
    def _require_upstream(self) -> "InterventionAnalyzeRequest":
        if not any(
            [
                self.issue_id and self.issue_id.strip(),
                self.root_cause_analysis_id and self.root_cause_analysis_id.strip(),
                self.system_thinking_analysis_id and self.system_thinking_analysis_id.strip(),
                self.alignment_analysis_id and self.alignment_analysis_id.strip(),
            ]
        ):
            raise ValueError(
                "At least one of issue_id, root_cause_analysis_id, "
                "system_thinking_analysis_id, or alignment_analysis_id must be provided."
            )
        return self


class InterventionPointIdentifyRequest(BaseModel):
    issue_id: str | None = Field(default=None, max_length=64)
    root_cause_analysis_id: str | None = Field(default=None, max_length=64)
    system_thinking_analysis_id: str | None = Field(default=None, max_length=64)
    alignment_analysis_id: str | None = Field(default=None, max_length=64)
    include_unvalidated_causes: bool = Field(default=False)


class InterventionGenerateRequest(BaseModel):
    analysis_id: str = Field(..., min_length=1, max_length=64)
    time_horizons: list[TimeHorizon] = Field(default_factory=lambda: ["short_term", "medium_term", "long_term"])
    use_llm: bool = Field(default=False)


class ResourceRequirementSchema(BaseModel):
    resource_category: str
    description: str
    quantity: float | None = None
    unit: str | None = None
    estimated_cost: float | None = None
    currency: str = "IDR"
    cost_basis: str | None = None
    estimate_status: Literal["estimated", "not_estimated"] = "not_estimated"
    source_ids: list[str] = Field(default_factory=list)


class InterventionPointSchema(BaseModel):
    intervention_point_id: str
    analysis_id: str
    name: str
    category: str
    description: str
    related_issue_ids: list[str] = Field(default_factory=list)
    related_cause_ids: list[str] = Field(default_factory=list)
    related_variable_ids: list[str] = Field(default_factory=list)
    related_relationship_ids: list[str] = Field(default_factory=list)
    related_loop_ids: list[str] = Field(default_factory=list)
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    policy_alignment_ids: list[str] = Field(default_factory=list)
    dimensions: dict[str, dict[str, Any]] = Field(default_factory=dict)
    assumptions: list[str] = Field(default_factory=list)
    uncertainty: str = ""
    extraction_method: str = "rule_based"
    validation_status: str = "unvalidated"


class FeasibilityAssessmentItem(BaseModel):
    assessment_id: str
    intervention_id: str
    dimension: FeasibilityDimension
    status: FeasibilityStatus = "not_assessed"
    rating: str | None = None
    rationale: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    reviewer_notes: str | None = None
    assessment_method: str = "rule_based"
    validation_status: str = "unvalidated"


class FeasibilityAssessRequest(BaseModel):
    dimensions: list[FeasibilityDimension] | None = None
    available_budget_idr: float | None = Field(default=None, ge=0.0)
    institutional_mandate_verified: bool = False
    technical_notes: str | None = None


class RiskItemSchema(BaseModel):
    risk_id: str
    intervention_id: str
    category: RiskCategory
    description: str
    potential_cause: str = ""
    potential_consequence: str = ""
    likelihood_assessment: Literal["low", "medium", "high", "unknown"] = "unknown"
    severity_assessment: Literal["low", "medium", "high", "unknown"] = "unknown"
    mitigation_options: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    risk_origin: Literal[
        "source_documented",
        "analyst_identified",
        "ai_generated_candidate",
        "expert_validated",
    ] = "ai_generated_candidate"
    validation_status: str = "unvalidated"


class RiskAssessRequest(BaseModel):
    categories: list[RiskCategory] | None = None


class DependencySchema(BaseModel):
    dependency_id: str
    analysis_id: str
    source_intervention_id: str
    target_intervention_id: str
    dependency_type: DependencyType
    rationale: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    validation_status: str = "unvalidated"


class TheoryOfChangeNodeSchema(BaseModel):
    node_id: str
    level: Literal["input", "activity", "output", "outcome", "impact"]
    label: str
    description: str = ""


class TheoryOfChangeLinkSchema(BaseModel):
    source_node_id: str
    target_node_id: str
    mechanism_description: str
    assumptions: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    validation_status: str = "unvalidated"


class TheoryOfChangeSchema(BaseModel):
    toc_id: str
    intervention_id: str
    version_number: int = 1
    inputs: list[TheoryOfChangeNodeSchema] = Field(default_factory=list)
    activities: list[TheoryOfChangeNodeSchema] = Field(default_factory=list)
    outputs: list[TheoryOfChangeNodeSchema] = Field(default_factory=list)
    outcomes: list[TheoryOfChangeNodeSchema] = Field(default_factory=list)
    impacts: list[TheoryOfChangeNodeSchema] = Field(default_factory=list)
    causal_links: list[TheoryOfChangeLinkSchema] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    external_factors: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    validation_status: str = "unvalidated"


class MonitoringIndicatorCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    definition: str = Field(..., min_length=1)
    indicator_level: IndicatorLevel
    calculation_formula: str = Field(..., min_length=1, max_length=512)
    unit: str | None = Field(default=None, max_length=64)
    baseline_value: str | None = Field(default=None, max_length=128)
    target_value: str | None = Field(default=None, max_length=128)
    measurement_frequency: str = Field(default="quarterly", max_length=64)
    data_source: str | None = Field(default=None, max_length=255)
    responsible_party: str | None = Field(default=None, max_length=255)
    disaggregation: list[str] = Field(default_factory=list)
    measurement_limitations: str = ""


class MonitoringIndicatorSchema(BaseModel):
    indicator_id: str
    intervention_id: str
    name: str
    definition: str
    indicator_level: IndicatorLevel
    calculation_formula: str
    unit: str | None = None
    baseline_value: str | None = None
    baseline_status: Literal["provided", "baseline_required"] = "baseline_required"
    target_value: str | None = None
    target_status: Literal["provided", "target_not_defined"] = "target_not_defined"
    measurement_frequency: str
    data_source: str
    responsible_party: str | None = None
    disaggregation: list[str] = Field(default_factory=list)
    measurement_limitations: str = ""
    validation_status: str = "unvalidated"


class InterventionCandidateSchema(BaseModel):
    intervention_id: str
    analysis_id: str
    name: str
    description: str
    intervention_type: str
    time_horizon: TimeHorizon
    proposed_start_period: str | None = None
    proposed_duration: str | None = None
    target_issue_ids: list[str] = Field(default_factory=list)
    target_cause_ids: list[str] = Field(default_factory=list)
    intervention_point_ids: list[str] = Field(default_factory=list)
    related_variable_ids: list[str] = Field(default_factory=list)
    related_relationship_ids: list[str] = Field(default_factory=list)
    related_sdg_target_ids: list[str] = Field(default_factory=list)
    related_policy_ids: list[str] = Field(default_factory=list)
    target_population: list[str] = Field(default_factory=list)
    stakeholders: list[dict[str, Any]] = Field(default_factory=list)
    resource_requirements: list[ResourceRequirementSchema] = Field(default_factory=list)
    expected_outputs: list[str] = Field(default_factory=list)
    expected_outcomes: list[str] = Field(default_factory=list)
    potential_impacts: list[str] = Field(default_factory=list)
    feasibility_assessments: list[FeasibilityAssessmentItem] = Field(default_factory=list)
    risks: list[RiskItemSchema] = Field(default_factory=list)
    dependencies: list[DependencySchema] = Field(default_factory=list)
    theory_of_change: TheoryOfChangeSchema | None = None
    indicators: list[MonitoringIndicatorSchema] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    generation_method: str = "deterministic_template"
    algorithm_version: str
    source_type: str = "generated_candidate"
    validation_status: str = "unvalidated"
    review_status: str = "pending"


class CompareInterventionsRequest(BaseModel):
    analysis_id: str = Field(..., min_length=1, max_length=64)
    candidate_ids: list[str] = Field(..., min_length=1)
    weights: dict[str, float] | None = None
    ranked: bool = Field(default=False)
    created_by: str = Field(default="analyst", max_length=128)


class ComparisonRowSchema(BaseModel):
    intervention_id: str
    name: str
    time_horizon: str
    dimensions: dict[str, str]
    missing_dimensions: list[str] = Field(default_factory=list)
    composite_score: float | None = None
    rank: int | None = None


class InterventionComparisonResponse(BaseModel):
    comparison_id: str
    analysis_id: str
    ranked: bool
    score_note: str = (
        "Composite comparison score is a configurable heuristic ordering, not a probability of success or predicted impact."
    )
    weights_used: dict[str, float]
    rows: list[ComparisonRowSchema]
    sensitivity_top_ids: dict[str, str] = Field(default_factory=dict)


class InterventionReviewRequest(BaseModel):
    decision: InterventionReviewDecision
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    reviewer_notes: str | None = Field(default=None, max_length=1000)
    validation_status: Literal["unvalidated", "reviewed", "verified"] = Field(default="unvalidated")
    evidence_references: list[str] = Field(default_factory=list)


class InterventionReviewSchema(BaseModel):
    review_id: str
    intervention_id: str
    reviewer_id: str
    decision: str
    previous_status: str
    new_status: str
    reviewer_notes: str | None = None
    evidence_references: list[str] = Field(default_factory=list)
    created_at: datetime


class InterventionReportSchema(BaseModel):
    analysis_id: str
    version_number: int = 1
    analysis_context: dict[str, Any]
    target_issue: dict[str, Any]
    intervention_points: list[InterventionPointSchema] = Field(default_factory=list)
    candidates: list[InterventionCandidateSchema] = Field(default_factory=list)
    dependencies: list[DependencySchema] = Field(default_factory=list)
    dependency_warnings: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    algorithm_version: str
    configuration_snapshot: dict[str, Any] = Field(default_factory=dict)
    execution_ms: float = 0.0
    created_at: datetime


class InterventionAnalysisSummary(BaseModel):
    analysis_id: str
    issue_id: str | None = None
    version_number: int
    validation_status: str
    review_status: str
    algorithm_version: str
    created_at: datetime


class PaginatedInterventionAnalysesResponse(BaseModel):
    items: list[InterventionAnalysisSummary]
    total: int
    page: int
    page_size: int
