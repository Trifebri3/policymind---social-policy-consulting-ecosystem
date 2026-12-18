"""Pydantic schemas for Sprint 8B Decision Synthesis & Report Intelligence."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

ConsistencyLevel = Literal[
    "consistent",
    "partially_consistent",
    "inconsistent",
    "insufficient_information",
    "not_assessed",
]
ContradictionType = Literal[
    "direct_contradiction",
    "contextual_difference",
    "temporal_difference",
    "geographic_difference",
    "population_difference",
    "methodological_difference",
    "unresolved",
]
ReportReviewDecision = Literal["approve", "reject", "request_revision"]


class EvidenceBundleItem(BaseModel):
    evidence_id: str
    document_id: str
    claim_id: str | None = None
    quote_text: str
    page_number: int | None = None
    section: str | None = None
    stance: str = "supports"
    source_type: str = "uploaded_document"
    validation_status: str = "unvalidated"
    is_synthetic: bool = False
    limitations: list[str] = Field(default_factory=list)


class ConsistencyAssessmentItem(BaseModel):
    check_id: str
    check_name: str
    status: ConsistencyLevel
    rationale: str
    references: list[str] = Field(default_factory=list)


class ContradictionItem(BaseModel):
    contradiction_id: str
    contradiction_type: ContradictionType
    claim_a_ref: str
    claim_b_ref: str
    source_refs: list[str] = Field(default_factory=list)
    explanation: str
    contextual_differences: list[str] = Field(default_factory=list)
    resolution_status: str = "unresolved"
    human_review_status: str = "pending_review"


class UncertaintyItem(BaseModel):
    uncertainty_id: str
    category: str
    description: str
    affected_refs: list[str] = Field(default_factory=list)


class EvidenceCoverageProfile(BaseModel):
    dimensions: dict[str, dict[str, Any]] = Field(default_factory=dict)
    total_non_synthetic_citations: int = 0
    total_synthetic_citations: int = 0
    coverage_note: str = (
        "Citation count is not proof of strong evidence; source quality and independence are tracked separately."
    )


class DecisionFindingSchema(BaseModel):
    finding_id: str
    title: str
    description: str
    category: str
    related_issue_ids: list[str] = Field(default_factory=list)
    evidence_references: list[str] = Field(default_factory=list)
    supporting_claims: list[str] = Field(default_factory=list)
    contradicting_claims: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    uncertainty: str = ""
    validation_status: str = "unvalidated"
    source_provenance: list[str] = Field(default_factory=list)


class DecisionAlternativeSchema(BaseModel):
    alternative_id: str
    title: str
    description: str
    target_issue: str
    target_root_causes: list[str] = Field(default_factory=list)
    intervention_references: list[str] = Field(default_factory=list)
    program_references: list[str] = Field(default_factory=list)
    expected_outputs: list[str] = Field(default_factory=list)
    expected_outcomes: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    trade_offs: list[str] = Field(default_factory=list)
    evidence_references: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    feasibility_status: str = "not_assessed"


class RecommendationSchema(BaseModel):
    recommendation_id: str
    title: str
    alternative_id: str
    rationale: str
    supporting_evidence: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    applicable_constraints: list[str] = Field(default_factory=list)
    trade_offs: list[str] = Field(default_factory=list)
    requires_human_approval: bool = True
    validation_status: str = "unvalidated"


class SynthesisSectionSchema(BaseModel):
    section_number: int
    section_key: str
    title: str
    completeness: Literal["complete", "partial", "missing_upstream_data"]
    content: str
    source_references: list[str] = Field(default_factory=list)


class SynthesisAnalyzeRequest(BaseModel):
    workflow_run_id: str = Field(..., min_length=1, max_length=64)
    tenant_id: str = Field(default="default_tenant", max_length=64)
    project_id: str = Field(default="default_project", max_length=64)
    created_by: str = Field(default="analyst", max_length=128)


class DecisionSynthesisSchema(BaseModel):
    synthesis_id: str
    workflow_run_id: str
    tenant_id: str
    project_id: str
    is_partial: bool = False
    executive_summary: str
    sections: list[SynthesisSectionSchema] = Field(default_factory=list)
    findings: list[DecisionFindingSchema] = Field(default_factory=list)
    evidence_bundle: list[EvidenceBundleItem] = Field(default_factory=list)
    consistency_checks: list[ConsistencyAssessmentItem] = Field(default_factory=list)
    contradictions: list[ContradictionItem] = Field(default_factory=list)
    uncertainties: list[UncertaintyItem] = Field(default_factory=list)
    evidence_coverage: EvidenceCoverageProfile
    alternatives: list[DecisionAlternativeSchema] = Field(default_factory=list)
    recommendations: list[RecommendationSchema] = Field(default_factory=list)
    algorithm_version: str
    created_at: datetime


class SynthesisSummarySchema(BaseModel):
    synthesis_id: str
    workflow_run_id: str
    tenant_id: str
    is_partial: bool
    algorithm_version: str
    created_at: datetime


class PaginatedSynthesesResponse(BaseModel):
    items: list[SynthesisSummarySchema]
    total: int
    page: int
    page_size: int


class ReportGenerateRequest(BaseModel):
    synthesis_id: str = Field(..., min_length=1, max_length=64)
    title: str | None = Field(default=None, max_length=512)
    tenant_id: str = Field(default="default_tenant", max_length=64)
    change_summary: str = Field(default="Initial generated Policy Intelligence Report.", max_length=500)
    generated_by: str = Field(default="analyst", max_length=128)


class ReportReviewRequest(BaseModel):
    decision: ReportReviewDecision
    reviewer_id: str = Field(..., min_length=1, max_length=128)
    comments: str | None = Field(default=None, max_length=1000)


class ReportReviewSchema(BaseModel):
    review_id: str
    report_id: str
    reviewer_id: str
    decision: str
    reviewed_version: int
    comments: str | None = None
    created_at: datetime


class ReportVersionSchema(BaseModel):
    version_id: str
    report_id: str
    version_number: int
    change_summary: str
    created_by: str
    created_at: datetime


class DecisionReportSchema(BaseModel):
    report_id: str
    synthesis_id: str
    workflow_run_id: str
    tenant_id: str
    project_id: str
    title: str
    report_version: int
    review_status: str
    sections: list[SynthesisSectionSchema] = Field(default_factory=list)
    findings: list[DecisionFindingSchema] = Field(default_factory=list)
    recommendations: list[RecommendationSchema] = Field(default_factory=list)
    contradictions: list[ContradictionItem] = Field(default_factory=list)
    uncertainties: list[UncertaintyItem] = Field(default_factory=list)
    evidence_bundle: list[EvidenceBundleItem] = Field(default_factory=list)
    generated_by: str
    created_at: datetime
