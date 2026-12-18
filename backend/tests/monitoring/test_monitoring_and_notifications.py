"""Tests for Sprint 10C Event Store, SSE Replay, Snapshots, Notifications, and Tenant Isolation."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app
from app.services.graph.graph_repository import InMemoryGraphRepository
from app.services.monitoring.monitoring_service import create_notification_idempotent


@pytest.fixture()
def mon_client(tmp_path: Path):
    settings = Settings(
        app_env="test",
        database_url=f"sqlite:///{(tmp_path / 'mon_10c.db').as_posix()}",
        qdrant_use_in_memory=True,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        app.state.graph_repo = InMemoryGraphRepository()
        yield client


def test_workflow_events_sse_replay_snapshot_and_tenant_isolation(mon_client: TestClient):
    wf = mon_client.post(
        "/api/v1/workflows/analyses",
        json={
            "tenant_id": "tenant-10c",
            "project_id": "proj-10c",
            "problem_statement": "Kekeringan dan kerentanan pangan di Kabupaten Bandung.",
            "domains": ["food_security"],
            "require_human_approval": False,
        },
    )
    assert wf.status_code == 200, wf.text
    run_id = wf.json()["run_id"]

    # Snapshot & Executions
    snap = mon_client.get(
        f"/api/v1/workflows/analyses/{run_id}/snapshot",
        headers={"X-Tenant-Id": "tenant-10c"},
    )
    assert snap.status_code == 200
    sdata = snap.json()
    assert sdata["last_event_sequence"] >= 3
    assert len(sdata["executions"]) >= 1
    assert any(e["event_type"] == "workflow.started" for e in sdata["events"])
    assert any(e["event_type"] == "workflow.completed" for e in sdata["events"])

    # SSE stream full & Last-Event-ID replay
    sse_full = mon_client.get(
        f"/api/v1/workflows/analyses/{run_id}/events",
        headers={"X-Tenant-Id": "tenant-10c"},
    )
    assert sse_full.status_code == 200
    assert "text/event-stream" in sse_full.headers["content-type"]
    assert "event: workflow.started" in sse_full.text
    assert ": heartbeat" in sse_full.text

    sse_replay = mon_client.get(
        f"/api/v1/workflows/analyses/{run_id}/events",
        headers={"X-Tenant-Id": "tenant-10c", "Last-Event-ID": str(sdata["last_event_sequence"])},
    )
    assert sse_replay.status_code == 200
    assert "event: workflow.started" not in sse_replay.text

    # Cross-tenant SSE stream & snapshot denied
    deny_sse = mon_client.get(
        f"/api/v1/workflows/analyses/{run_id}/events",
        headers={"X-Tenant-Id": "tenant-other"},
    )
    assert deny_sse.status_code == 403
    assert deny_sse.json()["error_code"] == "TENANT_ACCESS_DENIED"

    # Overview metrics
    ov = mon_client.get("/api/v1/monitoring/overview", headers={"X-Tenant-Id": "tenant-10c"})
    assert ov.status_code == 200
    assert ov.json()["completed_workflows"] == 1
    assert ov.json()["total_events_recorded"] >= 3


def test_persistent_notifications_deduplication_and_read_workflow(mon_client: TestClient):
    with mon_client.app.state.db.session_factory() as db:
        n1 = create_notification_idempotent(
            db,
            tenant_id="tenant-ntf",
            category="review",
            notification_type="review.required",
            title="Review Needed",
            message="Please review workflow.",
            idempotency_key="ntf-dedup-1",
        )
        n2 = create_notification_idempotent(
            db,
            tenant_id="tenant-ntf",
            category="review",
            notification_type="review.required",
            title="Review Needed",
            message="Please review workflow.",
            idempotency_key="ntf-dedup-1",
        )
        db.commit()
        assert n1.notification_id == n2.notification_id

    cnt = mon_client.get("/api/v1/notifications/unread-count", headers={"X-Tenant-Id": "tenant-ntf"})
    assert cnt.status_code == 200
    assert cnt.json()["unread_count"] == 1

    lst = mon_client.get("/api/v1/notifications", headers={"X-Tenant-Id": "tenant-ntf"})
    assert lst.status_code == 200
    nid = lst.json()["items"][0]["notification_id"]

    # Cross-tenant notification read denied
    deny_read = mon_client.patch(
        f"/api/v1/notifications/{nid}/read",
        headers={"X-Tenant-Id": "tenant-other"},
    )
    assert deny_read.status_code == 403

    ok_read = mon_client.patch(
        f"/api/v1/notifications/{nid}/read",
        headers={"X-Tenant-Id": "tenant-ntf"},
    )
    assert ok_read.status_code == 200
    assert ok_read.json()["read"] is True

    cnt2 = mon_client.get("/api/v1/notifications/unread-count", headers={"X-Tenant-Id": "tenant-ntf"})
    assert cnt2.json()["unread_count"] == 0
