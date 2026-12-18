"""Pydantic schemas for Sprint 6A SDG & National Policy Alignment Engine."""

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

AlignmentClassification = Literal[
    "direct_alignment",
    "indirect_alignment",
    "potential_alignment",
    "no_demonstrated_alignment",
    "conflicting_alignment",
]
AssessmentStatus = Literal[
    "not_searched",
    "search_incomplete",
    "no_relevant_document",
    "insufficient_evidence",
    "assessed",
]
EvidenceStatus = Literal[
    "verified_evidence",
    "source_cited",
    "insufficient_evidence",
    "synthetic_only",
    "none",
]
PolicyLevel = Literal[
    "international",
    "national",
    "ministry_agency",
    "provincial",
    "regency_municipal",
    "institutional",
]
PolicyLegalStatus = Literal[
    "active",
    "superseded",
    "amended",
    "repealed",
    "expired",
    "draft",
    "unknown",
]
AlignmentReviewDecision = Literal["approved", "rejected", "needs_revision", "needs_more_evidence"]


# ---------------------------------------------------------------------------
# SDG Taxonomy Schemas
# ---------------------------------------------------------------------------


class SDGIndicatorImportItem(BaseModel):
    indicator_code: str = Field(..., min_length=1, max_length=32)
    title: str = Field(..., min_length=1)
    tier: str | None = None
    unit: str | None = None
    source_reference: str | None = None


class SDGTargetImportItem(BaseModel):
    target_code: str = Field(..., min_length=1, max_length=32)
    title: str = Field(..., min_length=1)
    description: str = ""
    labels: dict[str, str] = Field(default_factory=dict)
    source_reference: str | None = None
    indicators: list[SDGIndicatorImportItem] = Field(default_factory=list)


class SDGGoalImportItem(BaseModel):
    goal_code: str = Field(..., min_length=1, max_length=32)
    goal_number: int = Field(..., ge=1, le=17)
    title: str = Field(..., min_length=1)
    description: str = ""
    labels: dict[str, str] = Field(default_factory=dict)
    source_reference: str | None = None
    targets: list[SDGTargetImportItem] = Field(default_factory=list)


class SDGFrameworkImportRequest(BaseModel):
    name: str = Field(default="UN Sustainable Development Goals", min_length=1, max_length=255)
    framework_version: str = Field(..., min_length=1, max_length=64)
    publishing_organization: str = Field(default="United Nations", min_length=1, max_length=255)
    publication_date: str | None = None
    effective_from: str | None = None
    effective_to: str | None = None
    source_url: str | None = None
    retrieval_date: str | None = None
    language: str = Field(default="en", max_length=16)
    goals: list[SDGGoalImportItem] = Field(..., min_length=1)


class SDGFrameworkSchema(BaseModel):
    framework_id: str
    name: str
    framework_version: str
    publishing_organization: str
    publication_date: str | None = None
    effective_from: str | None = None
    effective_to: str | None = None
    source_url: str | None = None
    retrieval_date: str | None = None
    language: str
    goal_count: int = 0
    created_at: datetime


class SDGGoalSchema(BaseModel):
    goal_id: str
    framework_id: str
    goal_code: str
    goal_number: int
    title: str
    description: str = ""
    labels: dict[str, str] = Field(default_factory=dict)
    source_reference: str | None = None


class SDGTargetSchema(BaseModel):
    target_id: str
    goal_id: str
    framework_id: str
    target_code: str
    title: str
    description: str = ""
    labels: dict[str, str] = Field(default_factory=dict)
    source_reference: str | None = None


class SDGIndicatorSchema(BaseModel):
    indicator_id: str
    target_id: str
    framework_id: str
    indicator_code: str
    title: str
    tier: str | None = None
    unit: str | None = None
    source_reference: str | None = None


# ---------------------------------------------------------------------------
# Policy Repository & Extraction Schemas
# ---------------------------------------------------------------------------


class PolicyDocumentCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=512)
    document_type: str = Field(..., min_length=1, max_length=64)
    issuing_authority: str = Field(..., min_length=1, max_length=255)
    jurisdiction: str = Field(..., min_length=1, max_length=255)
    country: str = Field(default="Indonesia", max_length=128)
    policy_level: PolicyLevel
    legal_status: PolicyLegalStatus = Field(default="active")
    domain: str | None = Field(default=None, max_length=64)
    publication_date: str | None = None
    effective_date: str | None = None
    expiry_date: str | None = None
    source_url: str | None = None
    source_document_id: str | None = None
    supersedes_document_id: str | None = None
    amended_by_document_id: str | None = None
    raw_text: str | None = None
    source_type: str = Field(default="official_policy", max_length=32)
    verification_status: Literal["unverified", "verified", "reviewed"] = Field(default="unverified")
    created_by: str = Field(default="analyst", max_length=128)


class PolicyProvisionSchema(BaseModel):
    provision_id: str
    policy_id: str
    element_type: str
    section_heading: str | None = None
    page_number: int | None = None
    table_ref: str | None = None
    row_index: int | None = None
    original_text: str
    normalized_text: str
    target_populations: list[str] = Field(default_factory=list)
    geographic_scope: str | None = None
    temporal_scope: str | None = None
    responsible_institution: str | None = None
    extraction_method: str
    algorithm_version: str
    validation_status: str


class PolicyIndicatorSchema(BaseModel):
    policy_indicator_id: str
    policy_id: str
    provision_id: str | None = None
    name: str
    target_value: str | None = None
    unit: str | None = None
    page_number: int | None = None
    validation_status: str


class PolicyDocumentSchema(BaseModel):
    policy_id: str
    title: str
    document_type: str
    issuing_authority: str
    jurisdiction: str
    country: str
    policy_level: str
    legal_status: str
    resolved_status_note: str | None = None
    domain: str | None = None
    publication_date: str | None = None
    effective_date: str | None = None
    expiry_date: str | None = None
    source_url: str | None = None
    source_document_id: str | None = None
    supersedes_document_id: str | None = None
    amended_by_document_id: str | None = None
    version: int
    source_type: str
    verification_status: str
    extraction_status: str
    provisions: list[PolicyProvisionSchema] = Field(default_factory=list)
    indicators: list[PolicyIndicatorSchema] = Field(default_factory=list)
    created_at: datetime


class PaginatedPolicyDocumentsResponse(BaseModel):
    items: list[PolicyDocumentSchema]
    total: int
    page: int
    page_size: int


# ---------------------------------------------------------------------------
# Alignment Analysis Schemas
# ---------------------------------------------------------------------------


class AnalysisPeriodFilter(BaseModel):
    start: date | None = None
    end: date | None = None

    @model_validator(mode="after")
    def _validate_range(self) -> "AnalysisPeriodFilter":
        if self.start and self.end and self.start > self.end:
            raise ValueError("analysis_period.start cannot be after analysis_period.end.")
        return self


class AlignmentAnalyzeRequest(BaseModel):
    issue_id: str | None = Field(default=None, max_length=64)
    issue_query: str | None = Field(default=None, max_length=512)
    root_cause_analysis_id: str | None = Field(default=None, max_length=64)
    system_thinking_analysis_id: str | None = Field(default=None, max_length=64)
    country: str = Field(default="Indonesia", max_length=128)
    province: str | None = Field(default=None, max_length=128)
    regency: str | None = Field(default=None, max_length=128)
    domain_filters: list[str] | None = None
    analysis_period: AnalysisPeriodFilter | None = None
    framework_version: str = Field(default="UN-SDG-2015-v1", max_length=64)
    policy_level_filters: list[PolicyLevel] | None = None
    include_historical_policies: bool = Field(default=False)
    require_verified_sources: bool = Field(default=False)
    ranking_profile: Literal["balanced", "evidence_first", "context_first"] = Field(default="balanced")
    created_by: str = Field(default="analyst", max_length=128)

    @model_validator(mode="after")
    def _require_context(self) -> "AlignmentAnalyzeRequest":
        if not any(
            [
                self.issue_id and self.issue_id.strip(),
                self.issue_query and self.issue_query.strip(),
                self.root_cause_analysis_id and self.root_cause_analysis_id.strip(),
                self.system_thinking_analysis_id and self.system_thinking_analysis_id.strip(),
            ]
        ):
            raise ValueError(
                "At least one of issue_id, issue_query, root_cause_analysis_id, "
                "or system_thinking_analysis_id must be provided."
            )
        return self


class AlignmentDimensionSchema(BaseModel):
    dimension: str
    value: Literal["high", "medium", "limited", "low", "none", "unknown"]
    numeric_score: float
    rationale: str
    supporting_refs: list[str] = Field(default_factory=list)
    contradicting_refs: list[str] = Field(default_factory=list)
    assessment_method: str = "rule_based"
    limitations: list[str] = Field(default_factory=list)


class AlignmentCandidateSchema(BaseModel):
    candidate_id: str
    analysis_id: str
    alignment_layer: Literal["sdg", "policy"]
    target_ref_id: str
    target_code: str
    target_title: str
    policy_id: str | None = None
    alignment_classification: AlignmentClassification
    assessment_status: AssessmentStatus
    evidence_status: EvidenceStatus
    matching_methods: list[str] = Field(default_factory=list)
    matching_rationale: str
    composite_rank_score: float = 0.0
    score_note: str = (
        "Composite alignment score is a configurable heuristic ordering, not impact or implementation proof."
    )
    dimensions: dict[str, AlignmentDimensionSchema] = Field(default_factory=dict)
    source_references: list[dict[str, Any]] = Field(default_factory=list)
    source_type: str = "extracted"
    validation_status: str = "unvalidated"
    review_status: str = "pending"


class PolicyGapSchema(BaseModel):
    gap_id: str
    gap_type: str
    description: str
    related_issue_ids: list[str] = Field(default_factory=list)
    related_sdg_targets: list[str] = Field(default_factory=list)
    related_policy_ids: list[str] = Field(default_factory=list)
    relevant_provision_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    assessment_status: str = "pending_review"
    limitations: list[str] = Field(default_factory=list)


class PolicyConflictSchema(BaseModel):
    conflict_id: str
    conflict_type: str
    policy_ids: list[str] = Field(default_factory=list)
    provision_ids: list[str] = Field(default_factory=list)
    comparison_rationale: str
    supporting_excerpts: list[str] = Field(default_factory=list)
    uncertainty: str = ""
    review_status: str = "pending_review"


class AlignmentReportSchema(BaseModel):
    analysis_id: str
    version: int = 1
    analysis_context: dict[str, Any]
    target_problem: dict[str, Any]
    sdg_alignments: list[AlignmentCandidateSchema] = Field(default_factory=list)
    policy_alignments: list[AlignmentCandidateSchema] = Field(default_factory=list)
    policy_gaps: list[PolicyGapSchema] = Field(default_factory=list)
    policy_conflicts: list[PolicyConflictSchema] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    framework_version: str
    algorithm_version: str
    configuration_snapshot: dict[str, Any] = Field(default_factory=dict)
    execution_ms: float = 0.0
    created_at: datetime


class AlignmentAnalysisSummary(BaseModel):
    analysis_id: str
    issue_id: str | None = None
    framework_version: str
    country: str
    province: str | None = None
    regency: str | None = None
    validation_status: str
    review_status: str
    algorithm_version: str
    created_at: datetime


class PaginatedAlignmentAnalysesResponse(BaseModel):
    items: list[AlignmentAnalysisSummary]
    total: int
    page: int
    page_size: int


class AlignmentCandidateReviewRequest(BaseModel):
    decision: AlignmentReviewDecision
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    reviewer_notes: str | None = Field(default=None, max_length=1000)
    validation_status: Literal["unvalidated", "reviewed", "verified"] = Field(default="unvalidated")
    evidence_references: list[str] = Field(default_factory=list)


class ExpertAlignmentReviewSchema(BaseModel):
    review_id: str
    candidate_id: str
    reviewer_id: str
    decision: str
    previous_status: str
    new_status: str
    reviewer_notes: str | None = None
    evidence_references: list[str] = Field(default_factory=list)
    created_at: datetime
