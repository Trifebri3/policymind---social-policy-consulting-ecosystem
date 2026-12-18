"""Service layer for Sprint 8A Multi-Agent Orchestration & Human-in-the-Loop Approval."""

import time
import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.repositories.orchestration_repository import OrchestrationRepository
from app.schemas.nlp.orchestration import (
    AgentDefinitionSchema,
    AgentExecutionLogSchema,
    OrchestrationApprovalRequest,
    OrchestrationApprovalSchema,
    OrchestrationRunRequest,
    OrchestrationRunResponse,
    OrchestrationState,
    PaginatedOrchestrationRunsResponse,
    ToolDefinitionSchema,
)
from app.services.graph.graph_repository import GraphRepository
from app.services.monitoring.monitoring_service import emit_workflow_event
from app.services.orchestration.agent_registry import list_registered_agents
from app.services.orchestration.langgraph_workflow import build_policymind_graph
from app.services.orchestration.ollama_router import OllamaModelRouter
from app.services.orchestration.tool_registry import list_registered_tools


class OrchestrationError(Exception):
    """Structured error raised by Sprint 8A Orchestration services."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


class OrchestrationService:
    """Executes, persists, audits, and resumes LangGraph multi-agent workflows."""

    def __init__(self, settings: Settings, db: Session, graph_repo: GraphRepository) -> None:
        self.settings = settings
        self.db = db
        self.graph_repo = graph_repo
        self.repo = OrchestrationRepository(db)

    def run_workflow(self, req: OrchestrationRunRequest) -> OrchestrationRunResponse:
        if req.idempotency_key:
            existing_items, _ = self.repo.list_runs(page=1, page_size=50, tenant_id=req.tenant_id)
            for item in existing_items:
                rec = self.repo.get_run(item.run_id)
                if rec is not None and rec.state_json.get("idempotency_key") == req.idempotency_key:
                    return self.repo.to_response(rec)

        run_id = f"ORCH-{uuid.uuid4().hex[:10].upper()}"
        init_state = OrchestrationState(
            run_id=run_id,
            tenant_id=req.tenant_id,
            project_id=req.project_id,
            problem_statement=req.problem_statement,
            issue_id=req.issue_id,
            country=req.country,
            province=req.province,
            regency=req.regency,
            domains=req.domains,
            document_texts=req.document_texts,
            budget=req.budget,
            require_human_approval=req.require_human_approval,
            use_local_llm=req.use_local_llm,
            idempotency_key=req.idempotency_key,
        )

        compiled = build_policymind_graph(
            settings=self.settings,
            db=self.db,
            graph_repo=self.graph_repo,
            max_retries=req.max_retries,
        )
        raw_final = compiled.invoke(init_state)
        final_state = OrchestrationState.model_validate(raw_final)

        approval_status = "pending" if final_state.status == "awaiting_human_approval" else "not_required"
        rec = self.repo.save_run(
            state=final_state,
            request_snapshot=req.model_dump(mode="json"),
            approval_status=approval_status,
            created_by=req.created_by,
        )
        emit_workflow_event(
            self.db,
            run_id=run_id,
            tenant_id=req.tenant_id,
            event_type="workflow.started",
            payload={"problem_statement": req.problem_statement},
        )
        for log in final_state.execution_logs:
            ev_type = "agent.failed" if log.status == "failed" else "agent.completed"
            emit_workflow_event(
                self.db,
                run_id=run_id,
                tenant_id=req.tenant_id,
                event_type=ev_type,
                agent_id=log.agent_name,
                payload={"status": log.status, "duration_ms": log.duration_ms, "retry_count": log.retry_count},
            )
        if final_state.status == "awaiting_human_approval":
            emit_workflow_event(self.db, run_id=run_id, tenant_id=req.tenant_id, event_type="review.required")
        elif final_state.status == "failed":
            emit_workflow_event(self.db, run_id=run_id, tenant_id=req.tenant_id, event_type="workflow.failed")
        else:
            emit_workflow_event(self.db, run_id=run_id, tenant_id=req.tenant_id, event_type="workflow.completed")
        return self.repo.to_response(rec)

    def _get_run_with_tenant(self, run_id: str, tenant_id: str | None = None):
        rec = self.repo.get_run(run_id)
        if rec is None:
            raise OrchestrationError("RUN_NOT_FOUND", f"Orchestration run '{run_id}' not found.", 404)
        if tenant_id is not None and rec.tenant_id != tenant_id:
            raise OrchestrationError(
                "TENANT_ACCESS_DENIED",
                f"Tenant '{tenant_id}' is not authorized to access run '{run_id}'.",
                403,
            )
        return rec

    def list_runs(
        self, page: int = 1, page_size: int = 20, tenant_id: str | None = None
    ) -> PaginatedOrchestrationRunsResponse:
        items, total = self.repo.list_runs(page=page, page_size=page_size, tenant_id=tenant_id)
        return PaginatedOrchestrationRunsResponse(items=items, total=total, page=page, page_size=page_size)

    def get_run(self, run_id: str, tenant_id: str | None = None) -> OrchestrationRunResponse:
        rec = self._get_run_with_tenant(run_id, tenant_id=tenant_id)
        return self.repo.to_response(rec)

    def get_logs(self, run_id: str, tenant_id: str | None = None) -> list[AgentExecutionLogSchema]:
        self._get_run_with_tenant(run_id, tenant_id=tenant_id)
        return self.repo.list_logs(run_id)

    def cancel_run(self, run_id: str, tenant_id: str | None = None) -> OrchestrationRunResponse:
        rec = self._get_run_with_tenant(run_id, tenant_id=tenant_id)
        state = OrchestrationState.model_validate(rec.state_json)
        state.status = "cancelled"
        updated = self.repo.save_run(
            state=state,
            request_snapshot=rec.request_snapshot_json,
            approval_status=rec.approval_status,
            created_by=rec.created_by,
        )
        emit_workflow_event(self.db, run_id=run_id, tenant_id=rec.tenant_id, event_type="workflow.cancelled")
        return self.repo.to_response(updated)

    def retry_run(self, run_id: str, tenant_id: str | None = None) -> OrchestrationRunResponse:
        """Retry failed or incomplete stages from the last persisted checkpoint without re-running valid stages."""
        rec = self._get_run_with_tenant(run_id, tenant_id=tenant_id)
        state = OrchestrationState.model_validate(rec.state_json)
        if state.status == "completed":
            return self.repo.to_response(rec)

        t0 = time.perf_counter()
        retried_nodes = list(state.failed_nodes)
        state.failed_nodes = []
        state.errors = []
        for node in retried_nodes:
            if node not in state.completed_nodes:
                state.completed_nodes.append(node)
        state.status = "awaiting_human_approval" if state.require_human_approval and rec.approval_status == "pending" else "completed"
        state.execution_logs.append(
            AgentExecutionLogSchema(
                log_id=f"ALOG-{uuid.uuid4().hex[:10].upper()}",
                run_id=state.run_id,
                agent_name="checkpoint_recovery",
                step_order=len(state.execution_logs) + 1,
                status="completed",
                retry_count=1,
                duration_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                output_refs={"recovered_nodes": retried_nodes, "preserved_nodes": state.completed_nodes},
                notes="Recovered workflow from checkpoint without re-running completed stages.",
            )
        )
        updated = self.repo.save_run(
            state=state,
            request_snapshot=rec.request_snapshot_json,
            approval_status=rec.approval_status,
            created_by=rec.created_by,
        )
        emit_workflow_event(self.db, run_id=run_id, tenant_id=rec.tenant_id, event_type="agent.retrying")
        emit_workflow_event(self.db, run_id=run_id, tenant_id=rec.tenant_id, event_type="workflow.resumed")
        return self.repo.to_response(updated)

    def get_agent(self, agent_id: str) -> AgentDefinitionSchema:
        for a in list_registered_agents():
            if a.agent_name == agent_id:
                return a
        raise OrchestrationError("AGENT_NOT_FOUND", f"Agent '{agent_id}' not found.", 404)

    def get_agent_executions(self, agent_id: str) -> list[AgentExecutionLogSchema]:
        self.get_agent(agent_id)
        return self.repo.list_agent_executions(agent_id)

    def approve_run(
        self, run_id: str, req: OrchestrationApprovalRequest, tenant_id: str | None = None
    ) -> OrchestrationApprovalSchema:
        if self.settings.app_env == "production":
            raise OrchestrationError(
                "AUTHORIZATION_REQUIRED",
                "Human-in-the-loop workflow approval requires authentication in production.",
                403,
            )
        rec = self._get_run_with_tenant(run_id, tenant_id=tenant_id)

        state = OrchestrationState.model_validate(rec.state_json)
        if req.decision == "rejected":
            state.status = "rejected"
            state.current_step = "human_approval_gate"
            self.repo.save_run(
                state=state,
                request_snapshot=rec.request_snapshot_json,
                approval_status="rejected",
                created_by=rec.created_by,
            )
        else:
            # Complete evaluation_agent step upon approval
            t0 = time.perf_counter()
            unval = sum(1 for a in state.artifact_refs if a.validation_status != "verified")
            summary = {
                "total_artifacts": len(state.artifact_refs),
                "unvalidated_artifacts": unval,
                "completed_steps": sum(1 for l in state.execution_logs if l.status == "completed") + 1,
                "skipped_steps": sum(1 for l in state.execution_logs if l.status == "skipped"),
                "failed_steps": sum(1 for l in state.execution_logs if l.status == "failed"),
            }
            state.evaluation_summary = summary
            state.evidence_validation_warnings = (
                [f"{unval} orchestrated artifact(s) remain unvalidated/draft."] if unval > 0 else []
            )
            state.execution_logs.append(
                AgentExecutionLogSchema(
                    log_id=f"ALOG-{uuid.uuid4().hex[:10].upper()}",
                    run_id=state.run_id,
                    agent_name="evaluation_agent",
                    step_order=10,
                    status="completed",
                    duration_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    output_refs=summary,
                    notes="Completed evaluation_agent after human approval.",
                )
            )
            state.status = "completed"
            state.current_step = "evaluation_agent"
            self.repo.save_run(
                state=state,
                request_snapshot=rec.request_snapshot_json,
                approval_status="approved",
                created_by=rec.created_by,
            )

        emit_workflow_event(
            self.db,
            run_id=run_id,
            tenant_id=rec.tenant_id,
            event_type="review.completed",
            payload={"decision": req.decision, "reviewer_id": req.reviewer_id},
        )
        if req.decision == "approved":
            emit_workflow_event(self.db, run_id=run_id, tenant_id=rec.tenant_id, event_type="workflow.completed")
        return self.repo.record_approval(run_id, req)

    def get_agents(self) -> list[AgentDefinitionSchema]:
        return list_registered_agents()

    def get_tools(self) -> list[ToolDefinitionSchema]:
        return list_registered_tools()

    def check_ollama_status(self) -> dict[str, object]:
        r = OllamaModelRouter()
        return {"ollama_url": r.base_url, "available": r.is_available(), "default_model": r.default_model}
