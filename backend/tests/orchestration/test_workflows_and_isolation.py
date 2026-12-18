"""Tests for /api/v1/workflows, /api/v1/agents, persistent checkpoints, cancel, and tenant isolation (Sprint 8A)."""


def test_workflows_agents_checkpoints_cancel_and_tenant_isolation(orch_client):
    # 1. Start workflow for tenant_a
    start = orch_client.post(
        "/api/v1/workflows/analyses",
        json={
            "problem_statement": "Penurunan produktivitas pertanian",
            "tenant_id": "tenant_a",
            "project_id": "proj_1",
            "issue_id": "ISS-FOD-8A",
            "require_human_approval": True,
        },
    )
    assert start.status_code == 200
    run_id = start.json()["run_id"]
    assert start.json()["status"] == "awaiting_human_approval"

    # 2. Cross-tenant access must be blocked (403)
    denied = orch_client.get(
        f"/api/v1/workflows/analyses/{run_id}",
        headers={"X-Tenant-Id": "tenant_b"},
    )
    assert denied.status_code == 403
    assert denied.json()["error_code"] == "TENANT_ACCESS_DENIED"

    # 3. Same-tenant access succeeds and exposes checkpoints, nodes, logs, reviews
    st = orch_client.get(
        f"/api/v1/workflows/analyses/{run_id}/status",
        headers={"X-Tenant-Id": "tenant_a"},
    )
    assert st.status_code == 200
    assert len(st.json()["checkpoints"]) >= 1

    nodes = orch_client.get(
        f"/api/v1/workflows/analyses/{run_id}/nodes",
        headers={"X-Tenant-Id": "tenant_a"},
    )
    assert nodes.status_code == 200 and len(nodes.json()) >= 9

    rev_list = orch_client.get(
        f"/api/v1/workflows/analyses/{run_id}/reviews",
        headers={"X-Tenant-Id": "tenant_a"},
    )
    assert rev_list.status_code == 200 and rev_list.json()["pending"] is True

    # 4. Resume via /workflows/analyses/{id}/resume
    resumed = orch_client.post(
        f"/api/v1/workflows/analyses/{run_id}/resume",
        headers={"X-Tenant-Id": "tenant_a"},
        json={"decision": "approved", "reviewer_id": "expert-a"},
    )
    assert resumed.status_code == 200 and resumed.json()["decision"] == "approved"

    # 5. Cancel workflow
    cancelled = orch_client.post(
        f"/api/v1/workflows/analyses/{run_id}/cancel",
        headers={"X-Tenant-Id": "tenant_a"},
    )
    assert cancelled.status_code == 200 and cancelled.json()["status"] == "cancelled"

    # 6. /api/v1/agents endpoints
    assert len(orch_client.get("/api/v1/agents").json()) == 10
    ag = orch_client.get("/api/v1/agents/root_cause_agent")
    assert ag.status_code == 200 and ag.json()["agent_name"] == "root_cause_agent"
    execs = orch_client.get("/api/v1/agents/root_cause_agent/executions")
    assert execs.status_code == 200 and len(execs.json()) >= 1
