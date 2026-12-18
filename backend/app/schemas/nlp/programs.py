"""Pydantic schemas for Sprint 7A Program Registry & Program Matching Engine."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

ProgramLifecycleStatus = Literal[
    "draft",
    "proposed",
    "approved",
    "active",
    "suspended",
    "completed",
    "cancelled",
    "archived",
    "unknown",
]
CoverageStatus = Literal[
    "covered",
    "partially_covered",
    "no_match_found",
    "insufficient_information",
    "not_assessed",
]
ProgramOverlapType = Literal["overlap", "complementarity", "dependency", "potential_conflict"]
ProgramReviewDecision = Literal["approved", "rejected", "needs_revision", "needs_more_evidence"]


class ProgramCreateRequest(BaseModel):
    program_code: str | None = Field(default=None, max_length=64)
    name: str = Field(..., min_length=1, max_length=512)
    description: str = ""
    program_type: str = Field(..., min_length=1, max_length=64)
    categories: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    implementing_organizations: list[str] = Field(default_factory=list)
    funding_organizations: list[str] = Field(default_factory=list)
    objectives: list[str] = Field(default_factory=list)
    activities: list[str] = Field(default_factory=list)
    planned_outputs: list[str] = Field(default_factory=list)
    intended_outcomes: list[str] = Field(default_factory=list)
    target_population: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    start_date: str | None = None
    end_date: str | None = None
    program_status: ProgramLifecycleStatus = Field(default="unknown")
    budget: float | None = Field(default=None, ge=0.0)
    currency: str = Field(default="IDR", max_length=16)
    capacity: int | None = Field(default=None, ge=0)
    resource_requirements: list[dict[str, Any]] = Field(default_factory=list)
    issue_ids: list[str] = Field(default_factory=list)
    cause_ids: list[str] = Field(default_factory=list)
    intervention_ids: list[str] = Field(default_factory=list)
    sdg_target_ids: list[str] = Field(default_factory=list)
    policy_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    raw_text: str | None = None
    source_type: str = Field(default="manual_registration", max_length=64)
    created_by: str = Field(default="analyst", max_length=128)


class ProgramUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=512)
    description: str | None = None
    program_status: ProgramLifecycleStatus | None = None
    locations: list[str] | None = None
    target_population: list[str] | None = None
    activities: list[str] | None = None
    budget: float | None = Field(default=None, ge=0.0)
    capacity: int | None = Field(default=None, ge=0)


class ProgramDuplicateCandidateSchema(BaseModel):
    duplicate_id: str
    program_a_id: str
    program_b_id: str
    similarity_score: float
    match_reason: str
    review_status: str


class ProgramSchema(BaseModel):
    program_id: str
    program_code: str | None = None
    name: str
    normalized_name: str
    description: str = ""
    program_type: str
    categories: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    implementing_organizations: list[str] = Field(default_factory=list)
    funding_organizations: list[str] = Field(default_factory=list)
    objectives: list[str] = Field(default_factory=list)
    activities: list[str] = Field(default_factory=list)
    planned_outputs: list[str] = Field(default_factory=list)
    intended_outcomes: list[str] = Field(default_factory=list)
    target_population: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    start_date: str | None = None
    end_date: str | None = None
    program_status: ProgramLifecycleStatus
    budget: float | None = None
    currency: str = "IDR"
    capacity: int | None = None
    resource_requirements: list[dict[str, Any]] = Field(default_factory=list)
    issue_ids: list[str] = Field(default_factory=list)
    cause_ids: list[str] = Field(default_factory=list)
    intervention_ids: list[str] = Field(default_factory=list)
    sdg_target_ids: list[str] = Field(default_factory=list)
    policy_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    source_type: str
    validation_status: str
    review_status: str
    provenance: dict[str, Any] = Field(default_factory=dict)
    duplicate_candidates: list[ProgramDuplicateCandidateSchema] = Field(default_factory=list)
    created_at: datetime


class PaginatedProgramsResponse(BaseModel):
    items: list[ProgramSchema]
    total: int
    page: int
    page_size: int


class ProgramImportRequest(BaseModel):
    format: Literal["json", "csv"]
    json_records: list[ProgramCreateRequest] = Field(default_factory=list)
    csv_text: str | None = None
    created_by: str = Field(default="importer", max_length=128)


class ProgramImportResponse(BaseModel):
    imported_count: int
    programs: list[ProgramSchema]
    duplicate_candidates_flagged: int


class ProgramReviewRequest(BaseModel):
    decision: ProgramReviewDecision
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    reviewer_notes: str | None = Field(default=None, max_length=1000)
    validation_status: Literal["unvalidated", "reviewed", "verified"] = Field(default="unvalidated")


class ProgramReviewSchema(BaseModel):
    review_id: str
    target_type: str
    target_id: str
    reviewer_id: str
    decision: str
    previous_status: str
    new_status: str
    reviewer_notes: str | None = None
    created_at: datetime


class ProgramMatchAnalyzeRequest(BaseModel):
    issue_id: str | None = Field(default=None, max_length=64)
    root_cause_analysis_id: str | None = Field(default=None, max_length=64)
    intervention_analysis_id: str | None = Field(default=None, max_length=64)
    location: str | None = Field(default=None, max_length=255)
    target_population: list[str] = Field(default_factory=list)
    period_start: str | None = None
    period_end: str | None = None
    include_inactive_programs: bool = Field(default=False)
    weights: dict[str, float] | None = None
    created_by: str = Field(default="analyst", max_length=128)

    @model_validator(mode="after")
    def _require_input(self) -> "ProgramMatchAnalyzeRequest":
        if not any(
            [
                self.issue_id and self.issue_id.strip(),
                self.root_cause_analysis_id and self.root_cause_analysis_id.strip(),
                self.intervention_analysis_id and self.intervention_analysis_id.strip(),
            ]
        ):
            raise ValueError(
                "At least one of issue_id, root_cause_analysis_id, or intervention_analysis_id must be provided."
            )
        return self


class ProgramMatchDimensionSchema(BaseModel):
    dimension: str
    status: Literal["assessed", "unknown", "missing_data"] = "assessed"
    result: Literal["high", "medium", "low", "unknown", "none"] = "unknown"
    rationale: str
    evidence_refs: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    assessment_method: str = "rule_based"


class ProgramMatchCandidateSchema(BaseModel):
    candidate_id: str
    analysis_id: str
    program_id: str
    program_name: str
    matching_methods: list[str] = Field(default_factory=list)
    dimensions: dict[str, ProgramMatchDimensionSchema] = Field(default_factory=dict)
    explanation: str
    composite_score: float | None = None
    score_note: str = "Matching score is a configurable heuristic ordering, not a probability of program success."
    assessment_status: str = "requires_review"
    validation_status: str = "unvalidated"
    review_status: str = "pending"


class ProgramCoverageGapSchema(BaseModel):
    gap_id: str
    coverage_level: str
    target_entity: str
    coverage_status: CoverageStatus
    relevant_program_ids: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    search_scope_note: str


class ProgramOverlapSchema(BaseModel):
    overlap_id: str
    program_a_id: str
    program_b_id: str
    relationship_type: ProgramOverlapType
    rationale: str
    evidence_ids: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    validation_status: str = "unvalidated"


class ProgramCompareRequest(BaseModel):
    analysis_id: str = Field(..., min_length=1, max_length=64)
    program_ids: list[str] = Field(..., min_length=1)
    weights: dict[str, float] | None = None
    ranked: bool = Field(default=False)


class ProgramComparisonResponse(BaseModel):
    analysis_id: str
    ranked: bool
    rows: list[dict[str, Any]]
    sensitivity_top_ids: dict[str, str] = Field(default_factory=dict)


class ProgramIntelligenceReportSchema(BaseModel):
    analysis_id: str
    analysis_context: dict[str, Any]
    registry_scope: dict[str, Any]
    matches: list[ProgramMatchCandidateSchema] = Field(default_factory=list)
    coverage_gaps: list[ProgramCoverageGapSchema] = Field(default_factory=list)
    overlaps: list[ProgramOverlapSchema] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    algorithm_version: str
    configuration_snapshot: dict[str, Any] = Field(default_factory=dict)
    execution_ms: float = 0.0
    created_at: datetime


class ProgramMatchAnalysisSummary(BaseModel):
    analysis_id: str
    issue_id: str | None = None
    algorithm_version: str
    created_at: datetime


class PaginatedProgramMatchAnalysesResponse(BaseModel):
    items: list[ProgramMatchAnalysisSummary]
    total: int
    page: int
    page_size: int
