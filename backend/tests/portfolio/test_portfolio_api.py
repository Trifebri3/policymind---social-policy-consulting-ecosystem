"""Integration tests for all 15 Sprint 7B Portfolio Optimization API endpoints."""


def test_full_portfolio_optimization_api_workflow(port_client):
    # 1. POST /portfolio/analyze
    resp = port_client.post(
        "/api/v1/portfolio/analyze",
        json={
            "name": "Regional Food & Climate Portfolio",
            "budget": 6.0,
            "currency": "IDR",
            "program_ids": ["P1", "P2", "P3"],
            "program_costs": {"P1": 3.0, "P2": 3.0, "P3": 4.0},
            "issue_priorities": {"ISS-1": 1.0, "ISS-2": 1.0},
            "contributions": [
                {"program_id": "P1", "issue_id": "ISS-1", "contribution_value": 0.9, "validation_status": "verified"},
                {"program_id": "P2", "issue_id": "ISS-2", "contribution_value": 0.8, "validation_status": "verified"},
                {"program_id": "P3", "issue_id": "ISS-1", "contribution_value": 0.5, "validation_status": "verified"},
                {"program_id": "P3", "issue_id": "ISS-2", "contribution_value": 0.5, "validation_status": "verified"},
            ],
        },
    )
    assert resp.status_code == 200
    rep = resp.json()
    analysis_id = rep["analysis_id"]
    sol_id = rep["solution"]["solution_id"]
    assert rep["solution"]["solver_status"] == "optimal"
    assert sorted(p["program_id"] for p in rep["solution"]["selected_programs"]) == ["P1", "P2"]

    # 2. GET /analyses, /analyses/{id}, /analyses/{id}/report
    assert port_client.get("/api/v1/portfolio/analyses").json()["total"] >= 1
    assert port_client.get(f"/api/v1/portfolio/analyses/{analysis_id}").status_code == 200
    assert port_client.get(f"/api/v1/portfolio/analyses/{analysis_id}/report").status_code == 200

    # 3. GET /solutions/{id} & sub-endpoints
    assert port_client.get(f"/api/v1/portfolio/solutions/{sol_id}").status_code == 200
    assert len(port_client.get(f"/api/v1/portfolio/solutions/{sol_id}/selected-programs").json()) == 2
    assert port_client.get(f"/api/v1/portfolio/solutions/{sol_id}/coverage").json()["ISS-1"] == 0.9
    assert len(port_client.get(f"/api/v1/portfolio/solutions/{sol_id}/constraints").json()) >= 1
    assert port_client.get(f"/api/v1/portfolio/solutions/{sol_id}/diagnostics").json()["is_infeasible"] is False

    # 4. POST /scenarios, GET /scenarios/{id}, POST /optimize, POST /compare, POST /sensitivity
    s1 = port_client.post(
        "/api/v1/portfolio/scenarios",
        json={"analysis_id": analysis_id, "name": "Tight Budget", "scenario_type": "conservative", "budget": 3.0},
    ).json()
    s2 = port_client.post(
        "/api/v1/portfolio/scenarios",
        json={"analysis_id": analysis_id, "name": "Expanded Budget", "scenario_type": "optimistic", "budget": 10.0},
    ).json()
    assert port_client.get(f"/api/v1/portfolio/scenarios/{s1['scenario_id']}").status_code == 200

    opt2 = port_client.post("/api/v1/portfolio/optimize", json={"analysis_id": analysis_id, "scenario_id": s1["scenario_id"]})
    assert opt2.status_code == 200 and opt2.json()["total_cost"] <= 3.0

    cmp_resp = port_client.post(
        "/api/v1/portfolio/compare",
        json={"analysis_id": analysis_id, "scenario_ids": [s1["scenario_id"], s2["scenario_id"]]},
    )
    assert cmp_resp.status_code == 200 and len(cmp_resp.json()["scenarios"]) == 2

    sens = port_client.post(
        "/api/v1/portfolio/sensitivity",
        json={"analysis_id": analysis_id, "budget_multipliers": [0.5, 1.0], "cost_multipliers": [1.0]},
    )
    assert sens.status_code == 200 and len(sens.json()["runs"]) == 2

    # 5. PATCH /solutions/{id}/review & Production 403 check
    rev = port_client.patch(
        f"/api/v1/portfolio/solutions/{sol_id}/review",
        json={"decision": "approved", "reviewer_id": "portfolio-lead-1", "validation_status": "reviewed"},
    )
    assert rev.status_code == 200 and rev.json()["decision"] == "approved"

    orig_env = port_client.app.state.settings.app_env
    port_client.app.state.settings.app_env = "production"
    try:
        blocked = port_client.patch(
            f"/api/v1/portfolio/solutions/{sol_id}/review",
            json={"decision": "approved", "reviewer_id": "portfolio-lead-1"},
        )
        assert blocked.status_code == 403
        assert blocked.json()["error_code"] == "AUTHORIZATION_REQUIRED"
    finally:
        port_client.app.state.settings.app_env = orig_env
