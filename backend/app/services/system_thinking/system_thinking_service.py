"""Orchestration service for Sprint 5B System Thinking & Causal Loop Analysis Engine."""

from collections import deque
import time
import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.repositories.root_cause_repository import RootCauseRepository
from app.repositories.system_thinking_repository import SystemThinkingRepository
from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.schemas.nlp.graph_traversal import GraphFilterSpec
from app.schemas.nlp.system_thinking import (
    CytoscapeDiagramResponse,
    FeedbackLoopSchema,
    LoopDetectRequest,
    LoopReviewRequest,
    ModelVersionCreateRequest,
    PaginatedLoopsResponse,
    PaginatedRelationshipsResponse,
    PaginatedSystemAnalysesResponse,
    PaginatedVariablesResponse,
    RelationshipReviewRequest,
    SystemModelVersionSchema,
    SystemThinkingAnalyzeRequest,
    SystemThinkingReportSchema,
    SystemValidationSchema,
    SystemVariableSchema,
    VariableExtractRequest,
    VariableReviewRequest,
)
from app.services.graph.graph_repository import GraphRepository
from app.services.graph_analytics.graph_filter_service import (
    node_matches_filter,
    relationship_matches_filter,
)
from app.services.root_cause.issue_resolver import resolve_target_issue
from app.services.system_thinking.graph_builder import build_bounded_system_graph
from app.services.system_thinking.loop_classifier import classify_feedback_loops
from app.services.system_thinking.loop_detector import detect_feedback_loops
from app.services.system_thinking.relationship_mapper import (
    SYSTEM_THINKING_ALGORITHM_VERSION,
    map_graph_relationships_to_variables,
)
from app.services.system_thinking.report_builder import (
    build_cytoscape_diagram,
    build_system_thinking_report,
)
from app.services.system_thinking.uncertainty_analyzer import analyze_system_uncertainties
from app.services.system_thinking.variable_extractor import (
    extract_variables_from_graph_nodes,
    extract_variables_from_texts,
)
from app.services.system_thinking.variable_normalizer import normalize_variables


class SystemThinkingError(Exception):
    """Structured error raised by Sprint 5B System Thinking services."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


class SystemThinkingService:
    """Coordinates variable extraction, relationship mapping, loop detection, review, and versioning."""

    def __init__(self, settings: Settings, db: Session, graph_repo: GraphRepository) -> None:
        self.settings = settings
        self.db = db
        self.graph_repo = graph_repo
        self.repo = SystemThinkingRepository(db)

    def _collect_bounded_subgraph(
        self,
        *,
        anchor_node_id: str,
        max_hops: int,
        max_graph_nodes: int,
        domain_filters: list[str] | None,
        geographic_scope: str | None,
        include_unreviewed: bool,
        include_associations: bool,
    ) -> tuple[list[GraphNodeSchema], list[GraphRelationshipSchema]]:
        spec = GraphFilterSpec(
            domains=domain_filters,
            geographic_scope=geographic_scope,
            mode="exploration" if include_unreviewed else "decision_support",
        )
        all_nodes, _ = self.graph_repo.list_nodes(page=1, page_size=max_graph_nodes)
        nodes_by_id = {n.id: n for n in all_nodes if node_matches_filter(n, spec) or n.id == anchor_node_id}
        all_rels, _ = self.graph_repo.list_relationships(page=1, page_size=max_graph_nodes * 4)

        adj: dict[str, list[tuple[str, GraphRelationshipSchema]]] = {}
        for r in all_rels:
            if not include_associations and r.relationship_type == "ASSOCIATED_WITH":
                continue
            if not relationship_matches_filter(r, spec):
                continue
            if r.source_node_id in nodes_by_id and r.target_node_id in nodes_by_id:
                adj.setdefault(r.source_node_id, []).append((r.target_node_id, r))
                adj.setdefault(r.target_node_id, []).append((r.source_node_id, r))

        visited_nodes: set[str] = {anchor_node_id} if anchor_node_id in nodes_by_id else set()
        queue: deque[tuple[str, int]] = deque([(anchor_node_id, 0)]) if anchor_node_id in nodes_by_id else deque()
        selected_rels: dict[str, GraphRelationshipSchema] = {}

        while queue and len(visited_nodes) < max_graph_nodes:
            curr, hop = queue.popleft()
            if hop >= max_hops:
                continue
            for nxt, rel in adj.get(curr, []):
                selected_rels[rel.relationship_id] = rel
                if nxt not in visited_nodes and len(visited_nodes) < max_graph_nodes:
                    visited_nodes.add(nxt)
                    queue.append((nxt, hop + 1))

        return [nodes_by_id[nid] for nid in visited_nodes], list(selected_rels.values())

    def analyze(self, req: SystemThinkingAnalyzeRequest) -> SystemThinkingReportSchema:
        t0 = time.perf_counter()
        analysis_id = f"ST-{uuid.uuid4().hex[:12].upper()}"

        target_issue_id = req.target_issue_id
        target_issue_name = req.target_issue_query or "System Analysis"

        if req.root_cause_analysis_id and not (target_issue_id or req.target_issue_query):
            rca_repo = RootCauseRepository(self.db)
            rca = rca_repo.get_analysis(req.root_cause_analysis_id)
            if rca is None:
                raise SystemThinkingError(
                    "RCA_NOT_FOUND",
                    f"Root Cause Analysis '{req.root_cause_analysis_id}' not found.",
                    404,
                )
            target_issue_id = rca.issue_id
            target_issue_name = rca.resolved_issue_name

        if target_issue_id or req.target_issue_query:
            outcome = resolve_target_issue(
                self.graph_repo,
                issue_id=target_issue_id,
                issue_query=req.target_issue_query,
                domain_filters=req.domain_filters,
            )
            if outcome.resolved_node is None:
                raise SystemThinkingError(
                    "AMBIGUOUS_TARGET_ISSUE",
                    "Multiple Issue nodes matched query; specify target_issue_id.",
                    400,
                )
            target_issue_id = outcome.resolved_node.id
            target_issue_name = outcome.resolved_node.canonical_name

        nodes, rels = self._collect_bounded_subgraph(
            anchor_node_id=target_issue_id or "",
            max_hops=req.max_hops,
            max_graph_nodes=req.max_graph_nodes,
            domain_filters=req.domain_filters,
            geographic_scope=req.geographic_scope,
            include_unreviewed=req.include_unreviewed,
            include_associations=req.include_associations,
        )

        raw_vars = extract_variables_from_graph_nodes(
            analysis_id=analysis_id,
            nodes=nodes,
            geographic_scope=req.geographic_scope,
            temporal_scope=req.temporal_scope,
        )
        norm_res = normalize_variables(raw_vars)
        relationships = map_graph_relationships_to_variables(
            analysis_id=analysis_id,
            variables=norm_res.variables,
            graph_relationships=rels,
        )

        nx_graph = build_bounded_system_graph(
            norm_res.variables,
            relationships,
            max_graph_nodes=req.max_graph_nodes,
            include_associations=req.include_associations,
            include_unreviewed=req.include_unreviewed,
        )
        raw_cycles, timed_out = detect_feedback_loops(
            nx_graph,
            max_loop_length=req.max_loop_length,
            max_loops=req.max_loops,
            query_timeout_seconds=req.query_timeout_seconds,
        )
        loops = classify_feedback_loops(
            analysis_id=analysis_id,
            cycles=raw_cycles,
            variables=norm_res.variables,
            relationships=relationships,
        )
        uncertainties, assumptions = analyze_system_uncertainties(
            relationships=relationships,
            loops=loops,
            ambiguous_pairs=norm_res.ambiguous_pairs,
            timed_out=timed_out,
        )

        exec_ms = (time.perf_counter() - t0) * 1000.0
        config_snap = req.model_dump(mode="json")
        report = build_system_thinking_report(
            analysis_id=analysis_id,
            version_number=1,
            target_issue={"issue_id": target_issue_id, "name": target_issue_name},
            context={
                "geographic_scope": req.geographic_scope,
                "temporal_scope": req.temporal_scope,
                "domain_filters": req.domain_filters or [],
                "root_cause_analysis_id": req.root_cause_analysis_id,
            },
            variables=norm_res.variables,
            relationships=relationships,
            loops=loops,
            uncertainty_findings=uncertainties,
            assumptions=assumptions,
            algorithm_version=SYSTEM_THINKING_ALGORITHM_VERSION,
            configuration_snapshot=config_snap,
            execution_ms=exec_ms,
        )

        self.repo.save_analysis_bundle(
            analysis_id=analysis_id,
            target_issue_id=target_issue_id,
            target_issue_name=target_issue_name,
            root_cause_analysis_id=req.root_cause_analysis_id,
            geographic_scope=req.geographic_scope,
            temporal_scope=req.temporal_scope,
            domain_filters=req.domain_filters or [],
            algorithm_version=SYSTEM_THINKING_ALGORITHM_VERSION,
            configuration_snapshot=config_snap,
            provenance={"node_count": len(nodes), "relationship_count": len(rels)},
            created_by=req.created_by,
            variables=norm_res.variables,
            relationships=relationships,
            loops=loops,
            assumptions=assumptions,
            report=report,
        )
        return report

    def extract_variables(self, req: VariableExtractRequest) -> list[SystemVariableSchema]:
        analysis_id = req.analysis_id or f"ST-ADHOC-{uuid.uuid4().hex[:8].upper()}"
        raw = extract_variables_from_texts(
            analysis_id=analysis_id,
            texts=req.texts,
            domain=req.domain,
            geographic_scope=req.geographic_scope,
            temporal_scope=req.temporal_scope,
        )
        if req.include_graph_nodes and req.target_issue_id:
            nodes, _ = self._collect_bounded_subgraph(
                anchor_node_id=req.target_issue_id,
                max_hops=req.max_hops,
                max_graph_nodes=500,
                domain_filters=[req.domain] if req.domain else None,
                geographic_scope=req.geographic_scope,
                include_unreviewed=True,
                include_associations=True,
            )
            raw.extend(
                extract_variables_from_graph_nodes(
                    analysis_id=analysis_id,
                    nodes=nodes,
                    geographic_scope=req.geographic_scope,
                    temporal_scope=req.temporal_scope,
                )
            )
        return normalize_variables(raw).variables

    def detect_loops(self, req: LoopDetectRequest) -> list[FeedbackLoopSchema]:
        analysis = self.repo.get_analysis(req.analysis_id)
        if analysis is None:
            raise SystemThinkingError("ANALYSIS_NOT_FOUND", f"Analysis '{req.analysis_id}' not found.", 404)
        vars_list, _ = self.repo.list_variables(req.analysis_id, page=1, page_size=1000)
        rels_list, _ = self.repo.list_relationships(req.analysis_id, page=1, page_size=2000)
        nx_graph = build_bounded_system_graph(vars_list, rels_list)
        raw_cycles, _ = detect_feedback_loops(
            nx_graph,
            max_loop_length=req.max_loop_length,
            max_loops=req.max_loops,
            query_timeout_seconds=req.query_timeout_seconds,
        )
        loops = classify_feedback_loops(
            analysis_id=req.analysis_id,
            cycles=raw_cycles,
            variables=vars_list,
            relationships=rels_list,
        )
        self.repo.replace_detected_loops(req.analysis_id, loops)
        return loops

    def list_analyses(self, page: int = 1, page_size: int = 20) -> PaginatedSystemAnalysesResponse:
        items, total = self.repo.list_analyses(page=page, page_size=page_size)
        return PaginatedSystemAnalysesResponse(items=items, total=total, page=page, page_size=page_size)

    def get_report(self, analysis_id: str) -> SystemThinkingReportSchema:
        rec = self.repo.get_analysis(analysis_id)
        if rec is None:
            raise SystemThinkingError("ANALYSIS_NOT_FOUND", f"Analysis '{analysis_id}' not found.", 404)
        return SystemThinkingReportSchema.model_validate(rec.report_json)

    def list_variables(self, analysis_id: str, page: int = 1, page_size: int = 50) -> PaginatedVariablesResponse:
        if self.repo.get_analysis(analysis_id) is None:
            raise SystemThinkingError("ANALYSIS_NOT_FOUND", f"Analysis '{analysis_id}' not found.", 404)
        items, total = self.repo.list_variables(analysis_id, page=page, page_size=page_size)
        return PaginatedVariablesResponse(items=items, total=total, page=page, page_size=page_size)

    def list_relationships(
        self, analysis_id: str, page: int = 1, page_size: int = 50
    ) -> PaginatedRelationshipsResponse:
        if self.repo.get_analysis(analysis_id) is None:
            raise SystemThinkingError("ANALYSIS_NOT_FOUND", f"Analysis '{analysis_id}' not found.", 404)
        items, total = self.repo.list_relationships(analysis_id, page=page, page_size=page_size)
        return PaginatedRelationshipsResponse(items=items, total=total, page=page, page_size=page_size)

    def list_loops(self, analysis_id: str, page: int = 1, page_size: int = 50) -> PaginatedLoopsResponse:
        if self.repo.get_analysis(analysis_id) is None:
            raise SystemThinkingError("ANALYSIS_NOT_FOUND", f"Analysis '{analysis_id}' not found.", 404)
        items, total = self.repo.list_loops(analysis_id, page=page, page_size=page_size)
        return PaginatedLoopsResponse(items=items, total=total, page=page, page_size=page_size)

    def get_diagram(self, analysis_id: str) -> CytoscapeDiagramResponse:
        rec = self.repo.get_analysis(analysis_id)
        if rec is None:
            raise SystemThinkingError("ANALYSIS_NOT_FOUND", f"Analysis '{analysis_id}' not found.", 404)
        vars_list, _ = self.repo.list_variables(analysis_id, page=1, page_size=1000)
        rels_list, _ = self.repo.list_relationships(analysis_id, page=1, page_size=2000)
        loops_list, _ = self.repo.list_loops(analysis_id, page=1, page_size=500)
        return build_cytoscape_diagram(
            analysis_id=analysis_id,
            version_number=rec.version_number,
            variables=vars_list,
            relationships=rels_list,
            loops=loops_list,
        )

    def _check_review_auth(self) -> None:
        if self.settings.app_env == "production":
            raise SystemThinkingError(
                "AUTHORIZATION_REQUIRED",
                "Expert review actions require authenticated authorization in production.",
                403,
            )

    def review_variable(self, variable_id: str, req: VariableReviewRequest) -> SystemValidationSchema:
        self._check_review_auth()
        res = self.repo.review_variable(variable_id, req)
        if res is None:
            raise SystemThinkingError("VARIABLE_NOT_FOUND", f"Variable '{variable_id}' not found.", 404)
        return res

    def review_relationship(self, relationship_id: str, req: RelationshipReviewRequest) -> SystemValidationSchema:
        self._check_review_auth()
        res = self.repo.review_relationship(relationship_id, req)
        if res is None:
            raise SystemThinkingError("RELATIONSHIP_NOT_FOUND", f"Relationship '{relationship_id}' not found.", 404)
        return res

    def review_loop(self, loop_id: str, req: LoopReviewRequest) -> SystemValidationSchema:
        self._check_review_auth()
        res = self.repo.review_loop(loop_id, req)
        if res is None:
            raise SystemThinkingError("LOOP_NOT_FOUND", f"Feedback loop '{loop_id}' not found.", 404)
        return res

    def create_version(self, analysis_id: str, req: ModelVersionCreateRequest) -> SystemModelVersionSchema:
        res = self.repo.create_model_version(
            analysis_id=analysis_id,
            created_by=req.created_by,
            change_summary=req.change_summary,
        )
        if res is None:
            raise SystemThinkingError("ANALYSIS_NOT_FOUND", f"Analysis '{analysis_id}' not found.", 404)
        return res
