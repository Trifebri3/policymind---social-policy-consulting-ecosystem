"""Integration tests for all 16 Sprint 6B Intervention Design API endpoints."""


def test_full_intervention_design_api_workflow(int_client):
    # First run Sprint 5A RCA so we have a real root_cause_analysis_id
    rca = int_client.post(
        "/api/v1/root-cause/analyze",
        json={"issue_id": "ISS-FOD-6B", "max_hops": 2, "require_approved_evidence": False},
    )
    assert rca.status_code == 200
    rca_id = rca.json()["analysis_id"]

    # 1. POST /analyze
    resp = int_client.post(
        "/api/v1/interventions/analyze",
        json={
            "issue_id": "ISS-FOD-6B",
            "root_cause_analysis_id": rca_id,
            "time_horizons": ["short_term", "medium_term", "long_term"],
        },
    )
    assert resp.status_code == 200
    rep = resp.json()
    analysis_id = rep["analysis_id"]
    assert analysis_id.startswith("INTAN-")
    assert len(rep["intervention_points"]) >= 1
    assert len(rep["candidates"]) >= 3
    cand_id = rep["candidates"][0]["intervention_id"]

    # 2. GET /analyses & GET /analyses/{id} & GET /analyses/{id}/report
    assert int_client.get("/api/v1/interventions/analyses").json()["total"] >= 1
    assert int_client.get(f"/api/v1/interventions/analyses/{analysis_id}").status_code == 200
    assert int_client.get(f"/api/v1/interventions/analyses/{analysis_id}/report").status_code == 200

    # 3. POST /points/identify & GET /analyses/{id}/points
    assert int_client.post("/api/v1/interventions/points/identify", json={"issue_id": "ISS-FOD-6B"}).status_code == 200
    assert len(int_client.get(f"/api/v1/interventions/analyses/{analysis_id}/points").json()) >= 1

    # 4. POST /generate & GET /analyses/{id}/candidates & GET /candidates/{id}
    assert int_client.post("/api/v1/interventions/generate", json={"analysis_id": analysis_id}).status_code == 200
    cands = int_client.get(f"/api/v1/interventions/analyses/{analysis_id}/candidates").json()
    assert len(cands) >= 3
    assert int_client.get(f"/api/v1/interventions/candidates/{cand_id}").status_code == 200

    # 5. POST /candidates/{id}/feasibility & /risks & /theory-of-change & GET /theory-of-change & POST /indicators
    fa = int_client.post(
        f"/api/v1/interventions/candidates/{cand_id}/feasibility",
        json={"available_budget_idr": 500000000.0},
    )
    assert fa.status_code == 200 and len(fa.json()) == 6

    rk = int_client.post(f"/api/v1/interventions/candidates/{cand_id}/risks", json={})
    assert rk.status_code == 200 and len(rk.json()) >= 5

    toc_post = int_client.post(f"/api/v1/interventions/candidates/{cand_id}/theory-of-change")
    assert toc_post.status_code == 200 and toc_post.json()["version_number"] == 2
    assert int_client.get(f"/api/v1/interventions/candidates/{cand_id}/theory-of-change").status_code == 200

    ind = int_client.post(
        f"/api/v1/interventions/candidates/{cand_id}/indicators",
        json={
            "name": "Soil organic matter index",
            "definition": "Average organic matter percentage",
            "indicator_level": "impact",
            "calculation_formula": "AVG(soil_organic_pct)",
            "unit": "percentage",
        },
    )
    assert ind.status_code == 200 and ind.json()["baseline_status"] == "baseline_required"

    # 6. POST /compare
    cmp_resp = int_client.post(
        "/api/v1/interventions/compare",
        json={
            "analysis_id": analysis_id,
            "candidate_ids": [c["intervention_id"] for c in cands[:2]],
            "ranked": True,
        },
    )
    assert cmp_resp.status_code == 200 and len(cmp_resp.json()["rows"]) == 2

    # 7. PATCH /candidates/{id}/review & Production 403 check
    rev = int_client.patch(
        f"/api/v1/interventions/candidates/{cand_id}/review",
        json={"decision": "approved", "reviewer_id": "expert-6b-1", "validation_status": "reviewed"},
    )
    assert rev.status_code == 200 and rev.json()["decision"] == "approved"

    orig_env = int_client.app.state.settings.app_env
    int_client.app.state.settings.app_env = "production"
    try:
        blocked = int_client.patch(
            f"/api/v1/interventions/candidates/{cand_id}/review",
            json={"decision": "approved", "reviewer_id": "expert-6b-1"},
        )
        assert blocked.status_code == 403
        assert blocked.json()["error_code"] == "AUTHORIZATION_REQUIRED"
    finally:
        int_client.app.state.settings.app_env = orig_env
