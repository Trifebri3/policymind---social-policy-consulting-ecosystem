"""End-to-end and unit tests for Sprint 8A LangGraph Multi-Agent Orchestration."""

from app.services.orchestration.ollama_router import OllamaModelRouter


def test_agent_tool_registries_and_ollama_fallback(orch_client):
    agents = orch_client.get("/api/v1/orchestration/agents").json()
    tools = orch_client.get("/api/v1/orchestration/tools").json()
    assert len(agents) == 10
    assert len(tools) == 10

    ollama_info = orch_client.get("/api/v1/orchestration/models/ollama").json()
    assert "available" in ollama_info

    # Offline fallback check
    offline_router = OllamaModelRouter(base_url="http://127.0.0.1:19999")
    res = offline_router.generate_structured_summary("test")
    assert res["provider"] == "deterministic_fallback"
    assert res["status"] == "ollama_unavailable"


def test_end_to_end_langgraph_workflow_all_ten_agents(orch_client):
    resp = orch_client.post(
        "/api/v1/orchestration/runs",
        json={
            "problem_statement": "Kabupaten mengalami risiko banjir, penurunan produktivitas pertanian, dan kerentanan ekonomi.",
            "issue_id": "ISS-FOD-8A",
            "country": "Indonesia",
            "province": "Jawa Barat",
            "regency": "Kabupaten Tasikmalaya",
            "domains": ["food_security"],
            "document_texts": [
                "Laporan daerah mencatat gangguan irigasi menurunkan produktivitas pertanian di Kabupaten Tasikmalaya."
            ],
            "budget": 10.0,
            "require_human_approval": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    run_id = data["run_id"]
    assert data["status"] == "completed"

    state = data["state"]
    assert len(state["document_ids"]) == 1
    assert state["root_cause_analysis_id"] is not None
    assert state["system_thinking_analysis_id"] is not None
    assert state["alignment_analysis_id"] is not None
    assert state["intervention_analysis_id"] is not None
    assert state["program_match_analysis_id"] is not None
    assert state["portfolio_analysis_id"] is not None
    assert state["evaluation_summary"]["completed_steps"] == 10
    assert state["evaluation_summary"]["failed_steps"] == 0

    # Verify persisted run & logs endpoints
    assert orch_client.get("/api/v1/orchestration/runs").json()["total"] >= 1
    assert orch_client.get(f"/api/v1/orchestration/runs/{run_id}").status_code == 200
    logs = orch_client.get(f"/api/v1/orchestration/runs/{run_id}/logs").json()
    assert len(logs) == 10


def test_conditional_skips_and_human_in_the_loop_approval(orch_client):
    # No document_texts, no budget, require_human_approval=True
    resp = orch_client.post(
        "/api/v1/orchestration/runs",
        json={
            "problem_statement": "Penurunan produktivitas pertanian lokal",
            "issue_id": "ISS-FOD-8A",
            "require_human_approval": True,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    run_id = data["run_id"]
    assert data["status"] == "awaiting_human_approval"
    assert data["approval_status"] == "pending"

    logs = orch_client.get(f"/api/v1/orchestration/runs/{run_id}/logs").json()
    by_name = {l["agent_name"]: l for l in logs}
    assert by_name["nlp_agent"]["status"] == "skipped"
    assert by_name["portfolio_optimization_agent"]["status"] == "skipped"
    assert "evaluation_agent" not in by_name

    # Approve and resume to completion
    app_resp = orch_client.post(
        f"/api/v1/orchestration/runs/{run_id}/approve",
        json={"decision": "approved", "reviewer_id": "lead-analyst", "notes": "Approved for synthesis."},
    )
    assert app_resp.status_code == 200
    assert app_resp.json()["decision"] == "approved"

    final_run = orch_client.get(f"/api/v1/orchestration/runs/{run_id}").json()
    assert final_run["status"] == "completed"
    assert final_run["approval_status"] == "approved"

    # Production auth guard
    orig_env = orch_client.app.state.settings.app_env
    orch_client.app.state.settings.app_env = "production"
    try:
        blocked = orch_client.post(
            f"/api/v1/orchestration/runs/{run_id}/approve",
            json={"decision": "approved", "reviewer_id": "lead-analyst"},
        )
        assert blocked.status_code == 403
        assert blocked.json()["error_code"] == "AUTHORIZATION_REQUIRED"
    finally:
        orch_client.app.state.settings.app_env = orig_env
