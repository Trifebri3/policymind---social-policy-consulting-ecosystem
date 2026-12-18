"""LangGraph StateGraph orchestrating the 10 POLICYMIND domain agents."""

from collections.abc import Callable
import time
import uuid

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.repositories.program_repository import ProgramRepository
from app.schemas.nlp.alignment import AlignmentAnalyzeRequest
from app.schemas.nlp.document import DocumentProcessRequest
from app.schemas.nlp.interventions import InterventionAnalyzeRequest
from app.schemas.nlp.orchestration import (
    AgentExecutionLogSchema,
    OrchestrationState,
    StructuredAgentRef,
)
from app.schemas.nlp.portfolio import ContributionCellInput, PortfolioAnalyzeRequest
from app.schemas.nlp.programs import ProgramMatchAnalyzeRequest
from app.schemas.nlp.root_cause import RootCauseAnalyzeRequest
from app.schemas.nlp.system_thinking import SystemThinkingAnalyzeRequest
from app.services.alignment.alignment_service import AlignmentService
from app.services.graph.graph_repository import GraphRepository
from app.services.interventions.intervention_service import InterventionService
from app.services.nlp_pipeline import DocumentIntelligenceService
from app.services.orchestration.ollama_router import OllamaModelRouter
from app.services.portfolio.portfolio_service import PortfolioService
from app.services.programs.program_service import ProgramService
from app.services.root_cause.issue_resolver import resolve_target_issue
from app.services.root_cause.root_cause_service import RootCauseService
from app.services.system_thinking.system_thinking_service import SystemThinkingService


def build_policymind_graph(
    *,
    settings: Settings,
    db: Session,
    graph_repo: GraphRepository,
    max_retries: int = 1,
    ollama_router: OllamaModelRouter | None = None,
):
    """Build and compile the LangGraph StateGraph for POLICYMIND Sprint 8A."""
    router = ollama_router or OllamaModelRouter()

    def _run_with_retry(
        state: OrchestrationState,
        agent_name: str,
        step_order: int,
        fn: Callable[[OrchestrationState], dict],
    ) -> dict:
        t0 = time.perf_counter()
        retries = 0
        last_err: Exception | None = None
        while retries <= max_retries:
            try:
                res = fn(state)
                dur = round((time.perf_counter() - t0) * 1000.0, 2)
                logs = list(state.execution_logs) + [
                    AgentExecutionLogSchema(
                        log_id=f"ALOG-{uuid.uuid4().hex[:10].upper()}",
                        run_id=state.run_id,
                        agent_name=agent_name,
                        step_order=step_order,
                        status=res.pop("_log_status", "completed"),
                        retry_count=retries,
                        duration_ms=dur,
                        input_refs=res.pop("_input_refs", {}),
                        output_refs=res.pop("_output_refs", {}),
                        validation_status=res.pop("_validation_status", "unvalidated"),
                        notes=res.pop("_notes", ""),
                    )
                ]
                res["execution_logs"] = logs
                res["current_step"] = agent_name
                return res
            except Exception as exc:
                last_err = exc
                retries += 1

        dur = round((time.perf_counter() - t0) * 1000.0, 2)
        logs = list(state.execution_logs) + [
            AgentExecutionLogSchema(
                log_id=f"ALOG-{uuid.uuid4().hex[:10].upper()}",
                run_id=state.run_id,
                agent_name=agent_name,
                step_order=step_order,
                status="failed",
                retry_count=retries - 1,
                duration_ms=dur,
                notes=str(last_err),
            )
        ]
        return {
            "execution_logs": logs,
            "errors": list(state.errors) + [f"{agent_name} failed: {last_err}"],
            "current_step": agent_name,
        }

    # 1. Research Agent
    def research_node(state: OrchestrationState) -> dict:
        def _exec(s: OrchestrationState) -> dict:
            queries = [s.problem_statement.strip()] + list(s.domains)
            if s.use_local_llm:
                router.generate_structured_summary(f"Formulate queries for: {s.problem_statement}")
            return {
                "research_queries": list(dict.fromkeys(queries)),
                "_input_refs": {"problem_statement": s.problem_statement},
                "_output_refs": {"queries_count": len(queries)},
                "_notes": "Formulated structured research queries.",
            }
        return _run_with_retry(state, "research_agent", 1, _exec)

    # 2. NLP Agent (conditional on document_texts)
    def nlp_node(state: OrchestrationState) -> dict:
        def _exec(s: OrchestrationState) -> dict:
            if not s.document_texts:
                return {
                    "_log_status": "skipped",
                    "_notes": "No raw document_texts supplied; skipped Sprint 3A ingestion.",
                }
            svc = DocumentIntelligenceService(db=db, settings=settings)
            doc_ids: list[str] = []
            refs = list(s.artifact_refs)
            for idx, txt in enumerate(s.document_texts):
                proc = svc.process_plain_text(DocumentProcessRequest(text=txt, title=f"Orchestrated Doc {idx + 1}"))
                doc_ids.append(proc.document.document_id)
                refs.append(
                    StructuredAgentRef(
                        artifact_type="document",
                        artifact_id=proc.document.document_id,
                        validation_status="unvalidated",
                        source_type="uploaded_document",
                        summary=f"Extracted {proc.document.chunk_count} chunk(s)",
                    )
                )
            return {
                "document_ids": doc_ids,
                "artifact_refs": refs,
                "_input_refs": {"document_count": len(s.document_texts)},
                "_output_refs": {"document_ids": doc_ids},
                "_notes": f"Processed {len(doc_ids)} document(s) via Sprint 3A.",
            }
        return _run_with_retry(state, "nlp_agent", 2, _exec)

    # 3. Knowledge Graph Agent
    def kg_node(state: OrchestrationState) -> dict:
        def _exec(s: OrchestrationState) -> dict:
            outcome = resolve_target_issue(
                graph_repo,
                issue_id=s.issue_id,
                issue_query=s.problem_statement if not s.issue_id else None,
                domain_filters=s.domains or None,
            )
            if outcome.resolved_node is None:
                return {
                    "_log_status": "skipped",
                    "_notes": "No single canonical Issue node resolved in Knowledge Graph.",
                }
            node = outcome.resolved_node
            refs = list(s.artifact_refs) + [
                StructuredAgentRef(
                    artifact_type="kg_issue_node",
                    artifact_id=node.id,
                    validation_status=node.validation_status,
                    source_type=node.source_type,
                    summary=node.canonical_name,
                )
            ]
            return {
                "issue_id": node.id,
                "kg_node_ids": [node.id],
                "artifact_refs": refs,
                "_output_refs": {"issue_id": node.id},
                "_validation_status": node.validation_status,
                "_notes": f"Resolved canonical Issue '{node.canonical_name}'.",
            }
        return _run_with_retry(state, "knowledge_graph_agent", 3, _exec)

    # 4. Root Cause Agent
    def root_cause_node(state: OrchestrationState) -> dict:
        def _exec(s: OrchestrationState) -> dict:
            if not s.issue_id:
                return {"_log_status": "skipped", "_notes": "Skipped RCA: no resolved issue_id."}
            svc = RootCauseService(settings=settings, db=db, graph_repo=graph_repo)
            rep = svc.analyze(
                RootCauseAnalyzeRequest(
                    issue_id=s.issue_id,
                    geographic_scope=s.regency or s.province,
                    domain_filters=s.domains or None,
                    require_approved_evidence=False,
                )
            )
            refs = list(s.artifact_refs) + [
                StructuredAgentRef(
                    artifact_type="root_cause_analysis",
                    artifact_id=rep.analysis_id,
                    validation_status="unvalidated",
                    summary=f"{len(rep.candidates)} candidate factors",
                )
            ]
            return {
                "root_cause_analysis_id": rep.analysis_id,
                "artifact_refs": refs,
                "_output_refs": {"root_cause_analysis_id": rep.analysis_id},
                "_notes": f"Identified {len(rep.candidates)} root-cause candidate(s).",
            }
        return _run_with_retry(state, "root_cause_agent", 4, _exec)

    # 5. System Thinking Agent
    def system_thinking_node(state: OrchestrationState) -> dict:
        def _exec(s: OrchestrationState) -> dict:
            if not s.issue_id:
                return {"_log_status": "skipped", "_notes": "Skipped System Thinking: no resolved issue_id."}
            svc = SystemThinkingService(settings=settings, db=db, graph_repo=graph_repo)
            rep = svc.analyze(
                SystemThinkingAnalyzeRequest(
                    target_issue_id=s.issue_id,
                    root_cause_analysis_id=s.root_cause_analysis_id,
                    geographic_scope=s.regency or s.province,
                    domain_filters=s.domains or None,
                )
            )
            refs = list(s.artifact_refs) + [
                StructuredAgentRef(
                    artifact_type="system_thinking_analysis",
                    artifact_id=rep.analysis_id,
                    validation_status="draft",
                    summary=f"{len(rep.variables)} vars, {len(rep.reinforcing_loops)} R / {len(rep.balancing_loops)} B loops",
                )
            ]
            return {
                "system_thinking_analysis_id": rep.analysis_id,
                "artifact_refs": refs,
                "_output_refs": {"system_thinking_analysis_id": rep.analysis_id},
                "_notes": f"Mapped {len(rep.variables)} variables and {len(rep.relationships)} relationships.",
            }
        return _run_with_retry(state, "system_thinking_agent", 5, _exec)

    # 6. Policy Alignment Agent
    def policy_alignment_node(state: OrchestrationState) -> dict:
        def _exec(s: OrchestrationState) -> dict:
            if not (s.issue_id or s.root_cause_analysis_id or s.system_thinking_analysis_id):
                return {"_log_status": "skipped", "_notes": "Skipped Alignment: no upstream context."}
            svc = AlignmentService(settings=settings, db=db, graph_repo=graph_repo)
            rep = svc.analyze(
                AlignmentAnalyzeRequest(
                    issue_id=s.issue_id,
                    root_cause_analysis_id=s.root_cause_analysis_id,
                    system_thinking_analysis_id=s.system_thinking_analysis_id,
                    country=s.country,
                    province=s.province,
                    regency=s.regency,
                    domain_filters=s.domains or None,
                )
            )
            refs = list(s.artifact_refs) + [
                StructuredAgentRef(
                    artifact_type="alignment_analysis",
                    artifact_id=rep.analysis_id,
                    validation_status="unvalidated",
                    summary=f"{len(rep.sdg_alignments)} SDG, {len(rep.policy_alignments)} policy",
                )
            ]
            return {
                "alignment_analysis_id": rep.analysis_id,
                "artifact_refs": refs,
                "_output_refs": {"alignment_analysis_id": rep.analysis_id},
                "_notes": f"Found {len(rep.sdg_alignments)} SDG and {len(rep.policy_alignments)} policy alignments.",
            }
        return _run_with_retry(state, "policy_alignment_agent", 6, _exec)

    # 7. Intervention Design Agent
    def intervention_node(state: OrchestrationState) -> dict:
        def _exec(s: OrchestrationState) -> dict:
            if not (s.issue_id or s.root_cause_analysis_id):
                return {"_log_status": "skipped", "_notes": "Skipped Intervention Design: no issue/RCA context."}
            svc = InterventionService(settings=settings, db=db, graph_repo=graph_repo)
            rep = svc.analyze(
                InterventionAnalyzeRequest(
                    issue_id=s.issue_id,
                    root_cause_analysis_id=s.root_cause_analysis_id,
                    system_thinking_analysis_id=s.system_thinking_analysis_id,
                    alignment_analysis_id=s.alignment_analysis_id,
                    geographic_scope=s.regency or s.province,
                )
            )
            refs = list(s.artifact_refs) + [
                StructuredAgentRef(
                    artifact_type="intervention_analysis",
                    artifact_id=rep.analysis_id,
                    validation_status="unvalidated",
                    summary=f"{len(rep.candidates)} intervention candidates",
                )
            ]
            return {
                "intervention_analysis_id": rep.analysis_id,
                "artifact_refs": refs,
                "_output_refs": {"intervention_analysis_id": rep.analysis_id},
                "_notes": f"Generated {len(rep.candidates)} intervention candidate(s).",
            }
        return _run_with_retry(state, "intervention_agent", 7, _exec)

    # 8. Program Matching Agent
    def program_matching_node(state: OrchestrationState) -> dict:
        def _exec(s: OrchestrationState) -> dict:
            if not (s.issue_id or s.root_cause_analysis_id or s.intervention_analysis_id):
                return {"_log_status": "skipped", "_notes": "Skipped Program Matching: no upstream context."}
            svc = ProgramService(settings=settings, db=db, graph_repo=graph_repo)
            rep = svc.analyze_matching(
                ProgramMatchAnalyzeRequest(
                    issue_id=s.issue_id,
                    root_cause_analysis_id=s.root_cause_analysis_id,
                    intervention_analysis_id=s.intervention_analysis_id,
                    location=s.regency or s.province,
                )
            )
            refs = list(s.artifact_refs) + [
                StructuredAgentRef(
                    artifact_type="program_match_analysis",
                    artifact_id=rep.analysis_id,
                    validation_status="unvalidated",
                    summary=f"{len(rep.matches)} matched programs",
                )
            ]
            return {
                "program_match_analysis_id": rep.analysis_id,
                "artifact_refs": refs,
                "_output_refs": {"program_match_analysis_id": rep.analysis_id},
                "_notes": f"Matched {len(rep.matches)} program(s).",
            }
        return _run_with_retry(state, "program_matching_agent", 8, _exec)

    # 9. Portfolio Optimization Agent (conditional on budget + registered programs)
    def portfolio_node(state: OrchestrationState) -> dict:
        def _exec(s: OrchestrationState) -> dict:
            if s.budget is None:
                return {"_log_status": "skipped", "_notes": "No budget supplied; skipped Portfolio Optimization."}
            progs, _ = ProgramRepository(db).list_programs(page=1, page_size=50)
            if not progs:
                return {"_log_status": "skipped", "_notes": "No registered programs in registry; skipped optimization."}
            issue_key = s.issue_id or "ISSUE-1"
            contribs = [
                ContributionCellInput(
                    program_id=p.program_id,
                    issue_id=issue_key,
                    contribution_value=0.5,
                    assessment_method="orchestrator_default_hypothesis",
                    validation_status="unvalidated",
                )
                for p in progs
                if p.budget is not None
            ]
            svc = PortfolioService(settings=settings, db=db)
            rep = svc.analyze(
                PortfolioAnalyzeRequest(
                    name=f"Orchestrated Portfolio for {s.run_id}",
                    budget=s.budget,
                    program_ids=[p.program_id for p in progs],
                    issue_priorities={issue_key: 1.0},
                    contributions=contribs,
                    allow_unvalidated_contributions=True,
                )
            )
            refs = list(s.artifact_refs) + [
                StructuredAgentRef(
                    artifact_type="portfolio_analysis",
                    artifact_id=rep.analysis_id,
                    validation_status="unvalidated",
                    summary=f"Solver: {rep.solution.solver_status}, selected: {len(rep.solution.selected_programs)}",
                )
            ]
            return {
                "portfolio_analysis_id": rep.analysis_id,
                "artifact_refs": refs,
                "_output_refs": {"portfolio_analysis_id": rep.analysis_id},
                "_notes": f"Portfolio status={rep.solution.solver_status}.",
            }
        return _run_with_retry(state, "portfolio_optimization_agent", 9, _exec)

    # Human-in-the-loop pause node
    def approval_gate_node(state: OrchestrationState) -> dict:
        if state.require_human_approval and state.status != "completed":
            return {
                "status": "awaiting_human_approval",
                "current_step": "human_approval_gate",
            }
        return {"current_step": "human_approval_gate"}

    # 10. Evaluation Agent
    def evaluation_node(state: OrchestrationState) -> dict:
        def _exec(s: OrchestrationState) -> dict:
            warnings: list[str] = []
            unvalidated_count = sum(1 for a in s.artifact_refs if a.validation_status != "verified")
            if unvalidated_count > 0:
                warnings.append(
                    f"{unvalidated_count} orchestrated artifact(s) remain unvalidated/draft and require expert review."
                )
            summary = {
                "total_artifacts": len(s.artifact_refs),
                "unvalidated_artifacts": unvalidated_count,
                "completed_steps": sum(1 for l in s.execution_logs if l.status == "completed") + 1,
                "skipped_steps": sum(1 for l in s.execution_logs if l.status == "skipped"),
                "failed_steps": sum(1 for l in s.execution_logs if l.status == "failed"),
            }
            return {
                "evidence_validation_warnings": warnings,
                "evaluation_summary": summary,
                "status": "completed",
                "_output_refs": summary,
                "_notes": "Completed evidence consistency audit.",
            }
        return _run_with_retry(state, "evaluation_agent", 10, _exec)

    def _route_after_approval(state: OrchestrationState) -> str:
        return "pause" if state.status == "awaiting_human_approval" else "evaluate"

    graph = StateGraph(OrchestrationState)
    graph.add_node("research_agent", research_node)
    graph.add_node("nlp_agent", nlp_node)
    graph.add_node("knowledge_graph_agent", kg_node)
    graph.add_node("root_cause_agent", root_cause_node)
    graph.add_node("system_thinking_agent", system_thinking_node)
    graph.add_node("policy_alignment_agent", policy_alignment_node)
    graph.add_node("intervention_agent", intervention_node)
    graph.add_node("program_matching_agent", program_matching_node)
    graph.add_node("portfolio_optimization_agent", portfolio_node)
    graph.add_node("human_approval_gate", approval_gate_node)
    graph.add_node("evaluation_agent", evaluation_node)

    graph.set_entry_point("research_agent")
    graph.add_edge("research_agent", "nlp_agent")
    graph.add_edge("nlp_agent", "knowledge_graph_agent")
    graph.add_edge("knowledge_graph_agent", "root_cause_agent")
    graph.add_edge("root_cause_agent", "system_thinking_agent")
    graph.add_edge("system_thinking_agent", "policy_alignment_agent")
    graph.add_edge("policy_alignment_agent", "intervention_agent")
    graph.add_edge("intervention_agent", "program_matching_agent")
    graph.add_edge("program_matching_agent", "portfolio_optimization_agent")
    graph.add_edge("portfolio_optimization_agent", "human_approval_gate")
    graph.add_conditional_edges(
        "human_approval_gate",
        _route_after_approval,
        {"pause": END, "evaluate": "evaluation_agent"},
    )
    graph.add_edge("evaluation_agent", END)

    return graph.compile()
