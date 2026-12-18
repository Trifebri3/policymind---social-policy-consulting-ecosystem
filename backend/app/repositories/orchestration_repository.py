"""SQLAlchemy repository for Sprint 8A Multi-Agent Orchestration runs, logs, and approvals."""

from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    AgentExecutionLogRecord,
    OrchestrationApprovalRecord,
    OrchestrationRunRecord,
    WorkflowCheckpointRecord,
    WorkflowEventRecord,
)
from app.schemas.nlp.orchestration import (
    AgentExecutionLogSchema,
    OrchestrationApprovalRequest,
    OrchestrationApprovalSchema,
    OrchestrationRunResponse,
    OrchestrationRunSummary,
    OrchestrationState,
)


class OrchestrationRepository:
    """Authoritative persistence for LangGraph workflow runs, agent logs, and human approvals."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save_run(
        self,
        *,
        state: OrchestrationState,
        request_snapshot: dict[str, Any],
        approval_status: str,
        created_by: str,
    ) -> OrchestrationRunRecord:
        existing = self.get_run(state.run_id)
        if existing is None:
            rec = OrchestrationRunRecord(
                run_id=state.run_id,
                tenant_id=state.tenant_id,
                project_id=state.project_id,
                workflow_version=state.workflow_version,
                problem_statement=state.problem_statement,
                issue_id=state.issue_id,
                status=state.status,
                current_step=state.current_step,
                require_human_approval=state.require_human_approval,
                approval_status=approval_status,
                state_json=state.model_dump(mode="json"),
                request_snapshot_json=request_snapshot,
                error_message="; ".join(state.errors) if state.errors else None,
                created_by=created_by,
            )
            self.db.add(rec)
        else:
            rec = existing
            rec.issue_id = state.issue_id
            rec.status = state.status
            rec.current_step = state.current_step
            rec.approval_status = approval_status
            rec.state_json = state.model_dump(mode="json")
            rec.error_message = "; ".join(state.errors) if state.errors else None

        # Sync execution logs idempotently
        old_logs = self.db.execute(
            select(AgentExecutionLogRecord).where(AgentExecutionLogRecord.run_id == state.run_id)
        ).scalars().all()
        for row in old_logs:
            self.db.delete(row)
        self.db.flush()

        for log in state.execution_logs:
            self.db.add(
                AgentExecutionLogRecord(
                    log_id=log.log_id,
                    run_id=state.run_id,
                    agent_name=log.agent_name,
                    step_order=log.step_order,
                    status=log.status,
                    retry_count=log.retry_count,
                    duration_ms=log.duration_ms,
                    input_refs_json=log.input_refs,
                    output_refs_json=log.output_refs,
                    validation_status=log.validation_status,
                    notes=log.notes,
                )
            )
        self.db.add(
            WorkflowCheckpointRecord(
                checkpoint_id=f"WCHK-{uuid.uuid4().hex[:10].upper()}",
                run_id=state.run_id,
                tenant_id=state.tenant_id,
                project_id=state.project_id,
                step_name=state.current_step,
                state_snapshot_json=state.model_dump(mode="json"),
            )
        )
        self.db.add(
            WorkflowEventRecord(
                event_id=f"WEVT-{uuid.uuid4().hex[:10].upper()}",
                run_id=state.run_id,
                event_type=f"status_{state.status}",
                detail=f"Step={state.current_step}, approval={approval_status}",
            )
        )
        self.db.commit()
        self.db.refresh(rec)
        return rec

    def get_run(self, run_id: str) -> OrchestrationRunRecord | None:
        return self.db.execute(
            select(OrchestrationRunRecord).where(OrchestrationRunRecord.run_id == run_id)
        ).scalar_one_or_none()

    def list_runs(
        self, page: int = 1, page_size: int = 20, tenant_id: str | None = None
    ) -> tuple[list[OrchestrationRunSummary], int]:
        stmt = select(OrchestrationRunRecord)
        cnt_stmt = select(func.count(OrchestrationRunRecord.id))
        if tenant_id:
            stmt = stmt.where(OrchestrationRunRecord.tenant_id == tenant_id)
            cnt_stmt = cnt_stmt.where(OrchestrationRunRecord.tenant_id == tenant_id)
        total = self.db.execute(cnt_stmt).scalar_one()
        rows = self.db.execute(
            stmt.order_by(OrchestrationRunRecord.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
        items = [
            OrchestrationRunSummary(
                run_id=r.run_id,
                problem_statement=r.problem_statement,
                status=r.status,
                approval_status=r.approval_status,
                workflow_version=r.workflow_version,
                created_at=r.created_at,
            )
            for r in rows
        ]
        return items, total

    def to_response(self, rec: OrchestrationRunRecord) -> OrchestrationRunResponse:
        return OrchestrationRunResponse(
            run_id=rec.run_id,
            workflow_version=rec.workflow_version,
            status=rec.status,  # type: ignore[arg-type]
            current_step=rec.current_step,
            approval_status=rec.approval_status,
            state=OrchestrationState.model_validate(rec.state_json),
            created_at=rec.created_at,
        )

    def list_logs(self, run_id: str) -> list[AgentExecutionLogSchema]:
        rows = self.db.execute(
            select(AgentExecutionLogRecord)
            .where(AgentExecutionLogRecord.run_id == run_id)
            .order_by(AgentExecutionLogRecord.step_order.asc())
        ).scalars().all()
        return [
            AgentExecutionLogSchema(
                log_id=r.log_id,
                run_id=r.run_id,
                agent_name=r.agent_name,
                step_order=r.step_order,
                status=r.status,  # type: ignore[arg-type]
                retry_count=r.retry_count,
                duration_ms=r.duration_ms,
                input_refs=dict(r.input_refs_json),
                output_refs=dict(r.output_refs_json),
                validation_status=r.validation_status,
                notes=r.notes,
            )
            for r in rows
        ]

    def list_agent_executions(self, agent_name: str, limit: int = 50) -> list[AgentExecutionLogSchema]:
        rows = self.db.execute(
            select(AgentExecutionLogRecord)
            .where(AgentExecutionLogRecord.agent_name == agent_name)
            .order_by(AgentExecutionLogRecord.created_at.desc())
            .limit(limit)
        ).scalars().all()
        return [
            AgentExecutionLogSchema(
                log_id=r.log_id,
                run_id=r.run_id,
                agent_name=r.agent_name,
                step_order=r.step_order,
                status=r.status,  # type: ignore[arg-type]
                retry_count=r.retry_count,
                duration_ms=r.duration_ms,
                input_refs=dict(r.input_refs_json),
                output_refs=dict(r.output_refs_json),
                validation_status=r.validation_status,
                notes=r.notes,
            )
            for r in rows
        ]

    def list_checkpoints(self, run_id: str) -> list[dict[str, Any]]:
        rows = self.db.execute(
            select(WorkflowCheckpointRecord)
            .where(WorkflowCheckpointRecord.run_id == run_id)
            .order_by(WorkflowCheckpointRecord.created_at.asc())
        ).scalars().all()
        return [
            {
                "checkpoint_id": r.checkpoint_id,
                "run_id": r.run_id,
                "tenant_id": r.tenant_id,
                "project_id": r.project_id,
                "step_name": r.step_name,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]

    def record_approval(
        self, run_id: str, req: OrchestrationApprovalRequest
    ) -> OrchestrationApprovalSchema:
        app = OrchestrationApprovalRecord(
            approval_id=f"OAPP-{uuid.uuid4().hex[:10].upper()}",
            run_id=run_id,
            reviewer_id=req.reviewer_id,
            decision=req.decision,
            notes=req.notes,
        )
        self.db.add(app)
        self.db.commit()
        self.db.refresh(app)
        return OrchestrationApprovalSchema(
            approval_id=app.approval_id,
            run_id=app.run_id,
            reviewer_id=app.reviewer_id,
            decision=app.decision,
            notes=app.notes,
            created_at=app.created_at,
        )
