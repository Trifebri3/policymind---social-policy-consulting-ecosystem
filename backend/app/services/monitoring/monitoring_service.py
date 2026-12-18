"""Persistent Event Store, Snapshot Reconciliation, SSE Stream, and Notification Center (Sprint 10C)."""

from datetime import datetime, timezone
import json
from typing import Any, Iterator
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import NotificationRecord, OrchestrationRunRecord, WorkflowEventRecord
from app.schemas.nlp.orchestration import OrchestrationState


class MonitoringError(Exception):
    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


def create_notification_idempotent(
    db: Session,
    *,
    tenant_id: str,
    category: str,
    notification_type: str,
    title: str,
    message: str,
    resource_type: str | None = None,
    resource_id: str | None = None,
    target_route: str | None = None,
    idempotency_key: str | None = None,
) -> NotificationRecord:
    """Create a notification once per idempotency_key to prevent duplicate alerts."""
    if idempotency_key:
        existing = db.execute(
            select(NotificationRecord).where(NotificationRecord.idempotency_key == idempotency_key)
        ).scalar_one_or_none()
        if existing is not None:
            return existing

    rec = NotificationRecord(
        notification_id=f"NTF-{uuid.uuid4().hex[:10].upper()}",
        tenant_id=tenant_id,
        category=category,
        notification_type=notification_type,
        title=title,
        message=message,
        resource_type=resource_type,
        resource_id=resource_id,
        target_route=target_route,
        idempotency_key=idempotency_key,
    )
    db.add(rec)
    db.flush()
    return rec


def emit_workflow_event(
    db: Session,
    *,
    run_id: str,
    tenant_id: str,
    event_type: str,
    agent_id: str | None = None,
    payload: dict[str, Any] | None = None,
    correlation_id: str | None = None,
    detail: str = "",
) -> WorkflowEventRecord:
    """Append a sequenced workflow event and emit corresponding notifications."""
    max_seq = db.execute(
        select(func.coalesce(func.max(WorkflowEventRecord.sequence_number), 0)).where(
            WorkflowEventRecord.run_id == run_id
        )
    ).scalar_one()
    next_seq = int(max_seq) + 1

    ev = WorkflowEventRecord(
        event_id=f"EVT-{uuid.uuid4().hex[:10].upper()}",
        run_id=run_id,
        tenant_id=tenant_id,
        event_type=event_type,
        event_version=1,
        sequence_number=next_seq,
        agent_id=agent_id,
        correlation_id=correlation_id,
        payload_json=payload or {},
        detail=detail or event_type,
    )
    db.add(ev)

    if event_type == "workflow.completed":
        create_notification_idempotent(
            db,
            tenant_id=tenant_id,
            category="analysis",
            notification_type=event_type,
            title="Analysis Workflow Completed",
            message=f"Workflow {run_id} finished technical execution and is ready for review.",
            resource_type="analysis",
            resource_id=run_id,
            target_route=f"/app/intelligence/{run_id}/overview",
            idempotency_key=f"{run_id}:completed:{next_seq}",
        )
    elif event_type == "workflow.failed":
        create_notification_idempotent(
            db,
            tenant_id=tenant_id,
            category="analysis",
            notification_type=event_type,
            title="Analysis Workflow Failed",
            message=f"Workflow {run_id} encountered a stage failure. Checkpoint recovery is available.",
            resource_type="analysis",
            resource_id=run_id,
            target_route=f"/app/intelligence/{run_id}/processing",
            idempotency_key=f"{run_id}:failed:{next_seq}",
        )
    elif event_type == "review.required":
        create_notification_idempotent(
            db,
            tenant_id=tenant_id,
            category="review",
            notification_type=event_type,
            title="Human Approval Required",
            message=f"Workflow {run_id} is paused at the human-in-the-loop review gate.",
            resource_type="analysis",
            resource_id=run_id,
            target_route=f"/app/intelligence/{run_id}/processing",
            idempotency_key=f"{run_id}:review_required:{next_seq}",
        )

    db.commit()
    db.refresh(ev)
    return ev


def get_workflow_snapshot(
    db: Session,
    *,
    run_id: str,
    tenant_id: str | None = None,
) -> dict[str, Any]:
    """Return authoritative workflow snapshot for SSE reconnection & state reconciliation."""
    rec = db.execute(
        select(OrchestrationRunRecord).where(OrchestrationRunRecord.run_id == run_id)
    ).scalar_one_or_none()
    if rec is None:
        raise MonitoringError("RUN_NOT_FOUND", f"Workflow run '{run_id}' not found.", 404)
    if tenant_id is not None and rec.tenant_id != tenant_id:
        raise MonitoringError("TENANT_ACCESS_DENIED", "Cross-tenant workflow monitoring denied.", 403)

    state = OrchestrationState.model_validate(rec.state_json)
    events = db.execute(
        select(WorkflowEventRecord)
        .where(WorkflowEventRecord.run_id == run_id)
        .order_by(WorkflowEventRecord.sequence_number.asc())
    ).scalars().all()
    last_seq = events[-1].sequence_number if events else 0

    available_actions: list[str] = ["view_details"]
    if state.status == "running":
        available_actions.append("cancel")
    if state.status in ("failed", "partially_completed", "cancelled"):
        available_actions.append("retry")
    if state.status == "awaiting_human_approval":
        available_actions.extend(["approve", "reject"])
    if state.status in ("completed", "partially_completed"):
        available_actions.append("view_results")

    return {
        "run_id": rec.run_id,
        "tenant_id": rec.tenant_id,
        "status": state.status,
        "current_step": state.current_step,
        "approval_status": rec.approval_status,
        "pending_review": state.status == "awaiting_human_approval",
        "completed_stages_count": len(state.completed_nodes),
        "failed_stages_count": len(state.failed_nodes),
        "last_event_sequence": last_seq,
        "available_actions": available_actions,
        "executions": [l.model_dump(mode="json") for l in state.execution_logs],
        "events": [
            {
                "event_id": e.event_id,
                "event_type": e.event_type,
                "sequence": e.sequence_number,
                "agent_id": e.agent_id,
                "occurred_at": e.created_at.isoformat(),
                "payload": e.payload_json,
            }
            for e in events
        ],
        "safe_error_summary": state.errors[:5],
    }


def stream_sse_events(
    db: Session,
    *,
    run_id: str,
    tenant_id: str | None = None,
    last_event_id: int = 0,
) -> Iterator[str]:
    """Yield SSE-formatted workflow events from sequence > last_event_id plus heartbeat."""
    snap = get_workflow_snapshot(db, run_id=run_id, tenant_id=tenant_id)
    for ev in snap["events"]:
        if int(ev["sequence"]) > last_event_id:
            data = json.dumps(ev)
            yield f"id: {ev['sequence']}\nevent: {ev['event_type']}\ndata: {data}\n\n"
    yield ": heartbeat\n\n"


def get_monitoring_overview(db: Session, tenant_id: str | None = None) -> dict[str, Any]:
    stmt = select(OrchestrationRunRecord)
    if tenant_id is not None:
        stmt = stmt.where(OrchestrationRunRecord.tenant_id == tenant_id)
    runs = db.execute(stmt).scalars().all()

    ev_stmt = select(func.count(WorkflowEventRecord.id))
    if tenant_id is not None:
        ev_stmt = ev_stmt.where(WorkflowEventRecord.tenant_id == tenant_id)
    total_events = int(db.execute(ev_stmt).scalar_one() or 0)

    return {
        "active_workflows": sum(1 for r in runs if r.status == "running"),
        "completed_workflows": sum(1 for r in runs if r.status == "completed"),
        "failed_workflows": sum(1 for r in runs if r.status in ("failed", "partially_completed")),
        "awaiting_review": sum(1 for r in runs if r.status == "awaiting_human_approval"),
        "total_workflows": len(runs),
        "total_events_recorded": total_events,
    }


def list_notifications(
    db: Session,
    *,
    tenant_id: str,
    category: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    stmt = select(NotificationRecord).where(NotificationRecord.tenant_id == tenant_id)
    if category and category != "all":
        stmt = stmt.where(NotificationRecord.category == category)
    rows = db.execute(stmt.order_by(NotificationRecord.created_at.desc())).scalars().all()
    start = (page - 1) * page_size
    items = rows[start : start + page_size]
    return {
        "items": [
            {
                "notification_id": r.notification_id,
                "category": r.category,
                "type": r.notification_type,
                "title": r.title,
                "message": r.message,
                "resource_type": r.resource_type,
                "resource_id": r.resource_id,
                "target_route": r.target_route,
                "read": r.read_at is not None,
                "read_at": r.read_at.isoformat() if r.read_at else None,
                "created_at": r.created_at.isoformat(),
            }
            for r in items
        ],
        "total": len(rows),
        "page": page,
        "page_size": page_size,
    }


def get_unread_count(db: Session, tenant_id: str) -> int:
    cnt = db.execute(
        select(func.count(NotificationRecord.id)).where(
            NotificationRecord.tenant_id == tenant_id,
            NotificationRecord.read_at.is_(None),
        )
    ).scalar_one()
    return int(cnt or 0)


def mark_notification_read(db: Session, notification_id: str, tenant_id: str) -> dict[str, Any]:
    rec = db.execute(
        select(NotificationRecord).where(NotificationRecord.notification_id == notification_id)
    ).scalar_one_or_none()
    if rec is None:
        raise MonitoringError("NOTIFICATION_NOT_FOUND", f"Notification '{notification_id}' not found.", 404)
    if rec.tenant_id != tenant_id:
        raise MonitoringError("TENANT_ACCESS_DENIED", "Cross-tenant notification access denied.", 403)
    if rec.read_at is None:
        rec.read_at = datetime.now(timezone.utc)
        db.commit()
    return {"notification_id": rec.notification_id, "read": True, "read_at": rec.read_at.isoformat()}


def mark_all_notifications_read(db: Session, tenant_id: str) -> dict[str, Any]:
    rows = db.execute(
        select(NotificationRecord).where(
            NotificationRecord.tenant_id == tenant_id,
            NotificationRecord.read_at.is_(None),
        )
    ).scalars().all()
    now = datetime.now(timezone.utc)
    for r in rows:
        r.read_at = now
    db.commit()
    return {"marked_read": len(rows)}
