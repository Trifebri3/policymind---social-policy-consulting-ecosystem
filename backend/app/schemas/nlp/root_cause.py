"""Pydantic schemas for Sprint 5A Root Cause Analysis Engine."""

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

FactorRole = Literal[
    "symptom",
    "issue",
    "intermediate_factor",
    "structural_driver_candidate",
    "root_cause_hypothesis",
    "validated_causal_factor",
    "unknown",
]
ReviewDecision = Literal["approved", "rejected", "needs_revision", "needs_more_evidence"]
AssessmentLevel = Literal["high", "medium", "limited", "low", "none", "unknown"]


class TimePeriodFilter(BaseModel):
    start: date | None = None
    end: date | None = None

    @model_validator(mode="after")
    def _check_order(self) -> "TimePeriodFilter":
        if self.start and self.end and self.start > self.end:
            raise ValueError("time_period.start cannot be after time_period.end.")
        return self


class RootCauseAnalyzeRequest(BaseModel):
    issue_id: str | None = Field(default=None, max_length=64)
    issue_query: str | None = Field(default=None, max_length=512)
    location_id: str | None = Field(default=None, max_length=64)
    geographic_scope: str | None = Field(default=None, max_length=255)
    domain_filters: list[str] | None = None
    time_period: TimePeriodFilter | None = None
    max_hops: int = Field(default=3, ge=1, le=5)
    include_associations: bool = Field(default=True)
    require_approved_evidence: bool = Field(default=True)
    include_unreviewed_candidates: bool = Field(default=False)
    ranking_profile: Literal["balanced", "causal_evidence_first", "contextual_fit_first"] = Field(
        default="balanced"
    )
    created_by: str = Field(default="analyst", max_length=128)

    @model_validator(mode="after")
    def _require_issue(self) -> "RootCauseAnalyzeRequest":
        if not (self.issue_id and self.issue_id.strip()) and not (self.issue_query and self.issue_query.strip()):
            raise ValueError("Either issue_id or issue_query must be provided.")
        return self


class IssueResolutionCandidate(BaseModel):
    issue_id: str
    canonical_name: str
    domain: str | None = None
    matching_method: str
    similarity_score: float
    explanation: str


class DimensionAssessmentSchema(BaseModel):
    dimension: str
    value: AssessmentLevel
    numeric_score: float
    rationale: str
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    contradicting_evidence_ids: list[str] = Field(default_factory=list)
    assessment_method: str = Field(default="rule_based")
    limitations: list[str] = Field(default_factory=list)


class CandidatePathSchema(BaseModel):
    path_id: str
    hop_count: int
    node_ids: list[str]
    relationship_ids: list[str]
    relationship_types: list[str]
    causal_statuses: list[str]


class CandidateEvidenceItem(BaseModel):
    link_id: str
    evidence_id: str
    claim_id: str | None = None
    document_id: str
    stance: Literal["supports", "contradicts", "contextualizes"]
    quote_text: str
    source_type: str
    validation_status: str


class RootCauseCandidateSchema(BaseModel):
    candidate_id: str
    analysis_id: str
    entity_id: str
    factor_name: str
    factor_role: FactorRole
    classification_method: str
    classification_rationale: str
    supporting_relation_ids: list[str] = Field(default_factory=list)
    rank_order: int
    composite_rank_score: float
    ranking_profile: str
    score_note: str = Field(
        default="Composite rank score is a deterministic heuristic ordering, not causal probability."
    )
    assessments: dict[str, DimensionAssessmentSchema] = Field(default_factory=dict)
    evidence_links: list[CandidateEvidenceItem] = Field(default_factory=list)
    paths: list[CandidatePathSchema] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    extraction_status: str = "extracted"
    validation_status: str = "unvalidated"
    review_status: str = "pending"
    publication_status: str = "unpublished"


class ContradictionFinding(BaseModel):
    contradiction_id: str
    candidate_id: str
    contradiction_type: str
    description: str
    claim_a: str
    claim_b: str
    source_refs: list[str]


class AlternativeExplanationSchema(BaseModel):
    alternative_id: str
    explanation_summary: str
    candidate_ids: list[str]
    supporting_evidence: list[str] = Field(default_factory=list)
    contradicting_evidence: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)


class EvidenceGapSchema(BaseModel):
    gap_id: str
    gap_type: str
    description: str
    affected_candidate_ids: list[str]
    why_it_matters: str
    suggested_information_needed: str


class RootCauseAnalysisSummary(BaseModel):
    analysis_id: str
    issue_id: str | None = None
    issue_query: str | None = None
    resolved_issue_name: str
    analysis_status: str
    validation_status: str
    review_status: str
    publication_status: str
    algorithm_version: str
    created_at: datetime


class RootCauseReportSchema(BaseModel):
    analysis_id: str
    status: Literal["completed", "selection_required"] = "completed"
    target_issue: dict[str, Any]
    ambiguous_candidates: list[IssueResolutionCandidate] = Field(default_factory=list)
    candidates: list[RootCauseCandidateSchema] = Field(default_factory=list)
    contradictions: list[ContradictionFinding] = Field(default_factory=list)
    alternative_explanations: list[AlternativeExplanationSchema] = Field(default_factory=list)
    evidence_gaps: list[EvidenceGapSchema] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    algorithm_version: str
    configuration_snapshot: dict[str, Any] = Field(default_factory=dict)
    graph_snapshot_reference: str
    execution_ms: float = 0.0
    created_at: datetime


class CandidateReviewRequest(BaseModel):
    decision: ReviewDecision
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    reviewer_notes: str | None = Field(default=None, max_length=1000)
    validation_status: Literal["unvalidated", "reviewed", "verified"] = Field(default="unvalidated")
    evidence_references: list[str] = Field(default_factory=list)


class ExpertReviewSchema(BaseModel):
    review_id: str
    candidate_id: str
    reviewer_id: str
    decision: str
    previous_status: str
    new_status: str
    reviewer_notes: str | None = None
    evidence_references: list[str] = Field(default_factory=list)
    created_at: datetime


class PaginatedAnalysesResponse(BaseModel):
    items: list[RootCauseAnalysisSummary]
    total: int
    page: int
    page_size: int


class PaginatedCandidatesResponse(BaseModel):
    analysis_id: str
    items: list[RootCauseCandidateSchema]
    total: int
    page: int
    page_size: int
