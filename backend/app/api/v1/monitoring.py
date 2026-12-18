"""Real-time Workflow Monitoring, SSE Events, Snapshots, and Notifications API (Sprint 10C)."""

from fastapi import APIRouter, Depends, Header, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.v1.orchestration import _err
from app.db.database import get_db
from app.services.monitoring.ml_studio_service import (
    get_ml_studio_overview,
    save_runtime_config,
)
from app.services.monitoring.monitoring_service import (
    MonitoringError,
    get_monitoring_overview,
    get_unread_count,
    get_workflow_snapshot,
    list_notifications,
    mark_all_notifications_read,
    mark_notification_read,
    stream_sse_events,
)

monitoring_router = APIRouter(tags=["Workflow Monitoring"])
notifications_router = APIRouter(prefix="/notifications", tags=["Notifications"])


@monitoring_router.get("/monitoring/overview", summary="Get Workflow Operations Center overview metrics")
def monitoring_overview(
    x_tenant_id: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    return get_monitoring_overview(db, tenant_id=x_tenant_id)


class MlStudioConfigRequest(BaseModel):
    confidence_threshold: float = Field(default=0.45, ge=0.1, le=0.95)
    rag_top_k: int = Field(default=5, ge=1, le=30)
    chunk_size_tokens: int = Field(default=500, ge=150, le=2000)
    chunk_overlap_pct: int = Field(default=12, ge=0, le=40)
    ollama_model: str = Field(default="llama3.1:8b", min_length=2, max_length=120)
    embedding_model: str = Field(default="intfloat/multilingual-e5-small", min_length=2, max_length=160)
    offline_fallback_enabled: bool = True
    human_review_required: bool = True


@monitoring_router.get("/monitoring/ml-studio", summary="Admin AI, RAG, Deep Learning & Training Studio metrics")
def monitoring_ml_studio(db: Session = Depends(get_db)):
    return get_ml_studio_overview(db)


@monitoring_router.post("/monitoring/ml-studio/config", summary="Update Admin AI, RAG & LLM runtime configuration")
def update_monitoring_ml_studio_config(payload: MlStudioConfigRequest):
    return {"status": "saved", "runtime_config": save_runtime_config(payload.model_dump())}


@monitoring_router.get("/workflows/analyses/{analysis_id}/snapshot", summary="Get authoritative workflow snapshot")
def workflow_snapshot(
    analysis_id: str,
    x_tenant_id: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    try:
        return get_workflow_snapshot(db, run_id=analysis_id, tenant_id=x_tenant_id)
    except MonitoringError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@monitoring_router.get("/workflows/analyses/{analysis_id}/executions", summary="Get agent execution history")
def workflow_executions(
    analysis_id: str,
    x_tenant_id: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    try:
        return get_workflow_snapshot(db, run_id=analysis_id, tenant_id=x_tenant_id)["executions"]
    except MonitoringError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@monitoring_router.get("/workflows/analyses/{analysis_id}/events", summary="Stream workflow events via SSE")
def workflow_events_sse(
    analysis_id: str,
    last_event_id: int = Header(default=0, alias="Last-Event-ID"),
    x_tenant_id: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    try:
        # Validate access before opening SSE stream
        get_workflow_snapshot(db, run_id=analysis_id, tenant_id=x_tenant_id)
    except MonitoringError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)

    return StreamingResponse(
        stream_sse_events(db, run_id=analysis_id, tenant_id=x_tenant_id, last_event_id=last_event_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@notifications_router.get("", summary="List persistent tenant-isolated notifications")
def get_notifications(
    category: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    x_tenant_id: str = Header(default="default_tenant"),
    db: Session = Depends(get_db),
):
    return list_notifications(db, tenant_id=x_tenant_id, category=category, page=page, page_size=page_size)


@notifications_router.get("/unread-count", summary="Get unread notification count")
def unread_notifications_count(
    x_tenant_id: str = Header(default="default_tenant"),
    db: Session = Depends(get_db),
):
    return {"unread_count": get_unread_count(db, tenant_id=x_tenant_id)}


@notifications_router.patch("/{notification_id}/read", summary="Mark a notification as read")
def read_notification(
    notification_id: str,
    x_tenant_id: str = Header(default="default_tenant"),
    db: Session = Depends(get_db),
):
    try:
        return mark_notification_read(db, notification_id=notification_id, tenant_id=x_tenant_id)
    except MonitoringError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@notifications_router.post("/read-all", summary="Mark all notifications as read")
def read_all_notifications(
    x_tenant_id: str = Header(default="default_tenant"),
    db: Session = Depends(get_db),
):
    return mark_all_notifications_read(db, tenant_id=x_tenant_id)
