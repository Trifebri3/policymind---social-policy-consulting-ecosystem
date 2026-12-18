"""Upstream context resolver for Sprint 6B Intervention Design."""

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.repositories.alignment_repository import AlignmentRepository
from app.repositories.root_cause_repository import RootCauseRepository
from app.repositories.system_thinking_repository import SystemThinkingRepository
from app.services.graph.graph_repository import GraphRepository
from app.services.root_cause.issue_resolver import resolve_target_issue


class InterventionError(Exception):
    """Structured error raised by Sprint 6B Intervention Design services."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


@dataclass
class InterventionContext:
    issue_id: str | None
    issue_name: str
    root_cause_candidates: list[dict] = field(default_factory=list)
    system_variables: list[dict] = field(default_factory=list)
    system_relationships: list[dict] = field(default_factory=list)
    feedback_loops: list[dict] = field(default_factory=list)
    sdg_target_ids: list[str] = field(default_factory=list)
    policy_ids: list[str] = field(default_factory=list)
    evidence_ids: list[str] = field(default_factory=list)


def resolve_intervention_context(
    *,
    db: Session,
    graph_repo: GraphRepository,
    issue_id: str | None = None,
    root_cause_analysis_id: str | None = None,
    system_thinking_analysis_id: str | None = None,
    alignment_analysis_id: str | None = None,
    include_unvalidated_causes: bool = False,
) -> InterventionContext:
    """Gather validated/tracked upstream outputs from Sprint 5A, 5B, and 6A."""
    resolved_issue_id = issue_id
    issue_name = "Development Problem"
    rca_cands: list[dict] = []
    st_vars: list[dict] = []
    st_rels: list[dict] = []
    st_loops: list[dict] = []
    sdg_ids: list[str] = []
    pol_ids: list[str] = []
    ev_ids: list[str] = []

    if root_cause_analysis_id:
        rca_repo = RootCauseRepository(db)
        rca = rca_repo.get_analysis(root_cause_analysis_id)
        if rca is None:
            raise InterventionError(
                "RCA_NOT_FOUND",
                f"Root Cause Analysis '{root_cause_analysis_id}' not found.",
                404,
            )
        resolved_issue_id = resolved_issue_id or rca.issue_id
        issue_name = rca.resolved_issue_name
        cands = rca_repo.list_candidates(root_cause_analysis_id, page=1, page_size=50).items
        for c in cands:
            if not include_unvalidated_causes and c.validation_status == "rejected":
                continue
            ev_list = [e.evidence_id for e in c.evidence_links]
            ev_ids.extend(ev_list)
            rca_cands.append(
                {
                    "entity_id": c.entity_id,
                    "factor_name": c.factor_name,
                    "factor_role": c.factor_role,
                    "validation_status": c.validation_status,
                    "evidence_ids": ev_list,
                }
            )

    if system_thinking_analysis_id:
        st_repo = SystemThinkingRepository(db)
        st = st_repo.get_analysis(system_thinking_analysis_id)
        if st is None:
            raise InterventionError(
                "SYSTEM_THINKING_NOT_FOUND",
                f"System Thinking Analysis '{system_thinking_analysis_id}' not found.",
                404,
            )
        resolved_issue_id = resolved_issue_id or st.target_issue_id
        if issue_name == "Development Problem":
            issue_name = st.target_issue_name
        vars_list, _ = st_repo.list_variables(system_thinking_analysis_id, page=1, page_size=100)
        rels_list, _ = st_repo.list_relationships(system_thinking_analysis_id, page=1, page_size=200)
        loops_list, _ = st_repo.list_loops(system_thinking_analysis_id, page=1, page_size=100)
        st_vars = [{"variable_id": v.variable_id, "display_name": v.display_name} for v in vars_list]
        st_rels = [{"relationship_id": r.relationship_id, "source": r.source_variable_id, "target": r.target_variable_id} for r in rels_list]
        st_loops = [{"loop_id": lp.loop_id, "loop_type": lp.loop_type, "variable_ids": lp.variable_ids} for lp in loops_list]

    if alignment_analysis_id:
        aln_repo = AlignmentRepository(db)
        aln = aln_repo.get_analysis(alignment_analysis_id)
        if aln is None:
            raise InterventionError(
                "ALIGNMENT_NOT_FOUND",
                f"Alignment Analysis '{alignment_analysis_id}' not found.",
                404,
            )
        resolved_issue_id = resolved_issue_id or aln.issue_id
        for c in aln_repo.list_candidates(alignment_analysis_id):
            if c.alignment_layer == "sdg" and c.alignment_classification != "no_demonstrated_alignment":
                sdg_ids.append(c.target_code)
            elif c.alignment_layer == "policy" and c.policy_id:
                pol_ids.append(c.policy_id)

    if resolved_issue_id:
        outcome = resolve_target_issue(graph_repo, issue_id=resolved_issue_id)
        if outcome.resolved_node is not None:
            issue_name = outcome.resolved_node.canonical_name

    return InterventionContext(
        issue_id=resolved_issue_id,
        issue_name=issue_name,
        root_cause_candidates=rca_cands,
        system_variables=st_vars,
        system_relationships=st_rels,
        feedback_loops=st_loops,
        sdg_target_ids=list(dict.fromkeys(sdg_ids)),
        policy_ids=list(dict.fromkeys(pol_ids)),
        evidence_ids=list(dict.fromkeys(ev_ids)),
    )
