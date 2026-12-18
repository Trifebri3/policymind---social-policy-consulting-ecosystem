"""Analysis context resolver integrating Sprint 5A Root Cause and Sprint 5B System Thinking outputs."""

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.repositories.root_cause_repository import RootCauseRepository
from app.repositories.system_thinking_repository import SystemThinkingRepository
from app.schemas.nlp.alignment import AlignmentAnalyzeRequest
from app.services.graph.graph_repository import GraphRepository
from app.services.root_cause.issue_resolver import resolve_target_issue


class AlignmentError(Exception):
    """Structured error raised by Sprint 6A Alignment services."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


@dataclass
class ResolvedAlignmentContext:
    issue_id: str | None
    issue_name: str
    issue_validation_status: str
    keywords: list[str] = field(default_factory=list)
    root_cause_factors: list[dict[str, str]] = field(default_factory=list)
    system_variables: list[dict[str, str]] = field(default_factory=list)
    geographic_terms: list[str] = field(default_factory=list)


def resolve_alignment_context(
    *,
    db: Session,
    graph_repo: GraphRepository,
    req: AlignmentAnalyzeRequest,
) -> ResolvedAlignmentContext:
    """Resolve target problem, Sprint 5A factors, Sprint 5B variables, and geographic context."""
    issue_id = req.issue_id
    issue_name = req.issue_query or "Development Problem"
    issue_val_status = "unvalidated"
    keywords: list[str] = []
    rca_factors: list[dict[str, str]] = []
    st_vars: list[dict[str, str]] = []

    if req.root_cause_analysis_id:
        rca_repo = RootCauseRepository(db)
        rca = rca_repo.get_analysis(req.root_cause_analysis_id)
        if rca is None:
            raise AlignmentError(
                "RCA_NOT_FOUND",
                f"Root Cause Analysis '{req.root_cause_analysis_id}' not found.",
                404,
            )
        issue_id = issue_id or rca.issue_id
        issue_name = rca.resolved_issue_name
        cands = rca_repo.list_candidates(req.root_cause_analysis_id, page=1, page_size=50).items
        for c in cands:
            rca_factors.append(
                {
                    "entity_id": c.entity_id,
                    "factor_name": c.factor_name,
                    "factor_role": c.factor_role,
                    "validation_status": c.validation_status,
                }
            )
            keywords.append(c.factor_name)

    if req.system_thinking_analysis_id:
        st_repo = SystemThinkingRepository(db)
        st = st_repo.get_analysis(req.system_thinking_analysis_id)
        if st is None:
            raise AlignmentError(
                "SYSTEM_THINKING_NOT_FOUND",
                f"System Thinking Analysis '{req.system_thinking_analysis_id}' not found.",
                404,
            )
        issue_id = issue_id or st.target_issue_id
        if issue_name == "Development Problem":
            issue_name = st.target_issue_name
        vars_list, _ = st_repo.list_variables(req.system_thinking_analysis_id, page=1, page_size=100)
        for v in vars_list:
            st_vars.append(
                {
                    "variable_id": v.variable_id,
                    "display_name": v.display_name,
                    "validation_status": v.validation_status,
                }
            )
            keywords.append(v.display_name)

    if issue_id or req.issue_query:
        outcome = resolve_target_issue(
            graph_repo,
            issue_id=issue_id,
            issue_query=req.issue_query,
            domain_filters=req.domain_filters,
        )
        if outcome.resolved_node is not None:
            issue_id = outcome.resolved_node.id
            issue_name = outcome.resolved_node.canonical_name
            issue_val_status = outcome.resolved_node.validation_status

    keywords.insert(0, issue_name)
    if req.domain_filters:
        keywords.extend(req.domain_filters)

    geo_terms = [g for g in (req.regency, req.province, req.country) if g]
    return ResolvedAlignmentContext(
        issue_id=issue_id,
        issue_name=issue_name,
        issue_validation_status=issue_val_status,
        keywords=list(dict.fromkeys(keywords)),
        root_cause_factors=rca_factors,
        system_variables=st_vars,
        geographic_terms=geo_terms,
    )
