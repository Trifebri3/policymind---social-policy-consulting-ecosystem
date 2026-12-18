"""Integration tests for all 13 Sprint 5B System Thinking API endpoints."""


def test_full_system_thinking_api_flow(st_client):
    # 1. POST /analyze
    resp = st_client.post(
        "/api/v1/system-thinking/analyze",
        json={"target_issue_id": "ISS-AGR", "max_hops": 4, "include_associations": True},
    )
    assert resp.status_code == 200
    report = resp.json()
    analysis_id = report["analysis_id"]
    assert analysis_id.startswith("ST-")
    assert len(report["reinforcing_loops"]) >= 1
    assert len(report["balancing_loops"]) >= 1
    # Pure actor 'Kelompok tani' and location 'Kabupaten Tasikmalaya' excluded
    var_names = {v["display_name"] for v in report["variables"]}
    assert "Kelompok tani" not in var_names
    assert "Kabupaten Tasikmalaya" not in var_names

    # 2. GET /analyses
    lst = st_client.get("/api/v1/system-thinking/analyses?page=1&page_size=10")
    assert lst.status_code == 200
    assert lst.json()["total"] >= 1

    # 3. GET /analyses/{analysis_id}
    det = st_client.get(f"/api/v1/system-thinking/analyses/{analysis_id}")
    assert det.status_code == 200
    assert det.json()["analysis_id"] == analysis_id

    # 4. POST /variables/extract
    ext = st_client.post(
        "/api/v1/system-thinking/variables/extract",
        json={"texts": ["Peningkatan produktivitas pertanian meningkatkan pendapatan petani."]},
    )
    assert ext.status_code == 200
    assert len(ext.json()) >= 2

    # 5. GET /analyses/{analysis_id}/variables
    v_resp = st_client.get(f"/api/v1/system-thinking/analyses/{analysis_id}/variables?page=1&page_size=3")
    assert v_resp.status_code == 200
    assert len(v_resp.json()["items"]) == 3

    # 6. GET /analyses/{analysis_id}/relationships
    r_resp = st_client.get(f"/api/v1/system-thinking/analyses/{analysis_id}/relationships?page=1&page_size=20")
    assert r_resp.status_code == 200
    assert r_resp.json()["total"] >= 6

    # 7. POST /loops/detect
    ld_resp = st_client.post(
        "/api/v1/system-thinking/loops/detect",
        json={"analysis_id": analysis_id, "max_loop_length": 6, "max_loops": 50},
    )
    assert ld_resp.status_code == 200
    assert len(ld_resp.json()) >= 2

    # 8. GET /analyses/{analysis_id}/loops
    lp_resp = st_client.get(f"/api/v1/system-thinking/analyses/{analysis_id}/loops")
    assert lp_resp.status_code == 200
    assert lp_resp.json()["total"] >= 2

    # 9. GET /analyses/{analysis_id}/diagram (Cytoscape.js contract)
    diag = st_client.get(f"/api/v1/system-thinking/analyses/{analysis_id}/diagram")
    assert diag.status_code == 200
    d_json = diag.json()
    assert "nodes" in d_json and "edges" in d_json and "loops" in d_json and "legend" in d_json
    assert len(d_json["nodes"]) >= 6
    assert "line_style" in d_json["edges"][0]["data"]
    assert "polarity_symbol" in d_json["edges"][0]["data"]


def test_invalid_request_and_production_review_auth(st_client):
    bad = st_client.post("/api/v1/system-thinking/analyze", json={})
    assert bad.status_code == 422

    ok = st_client.post("/api/v1/system-thinking/analyze", json={"target_issue_id": "ISS-AGR"})
    var_id = ok.json()["variables"][0]["variable_id"]

    orig_env = st_client.app.state.settings.app_env
    st_client.app.state.settings.app_env = "production"
    try:
        rev = st_client.patch(
            f"/api/v1/system-thinking/variables/{var_id}/review",
            json={"decision": "expert_validated", "reviewer_id": "expert-1"},
        )
        assert rev.status_code == 403
        assert rev.json()["error_code"] == "AUTHORIZATION_REQUIRED"
    finally:
        st_client.app.state.settings.app_env = orig_env
