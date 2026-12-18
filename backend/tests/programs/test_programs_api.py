"""Integration tests for all 17 Sprint 7A Program Registry & Matching API endpoints."""


def test_full_programs_and_matching_api_workflow(prog_client):
    # 1. GET /programs/categories
    cats = prog_client.get("/api/v1/programs/categories")
    assert cats.status_code == 200 and len(cats.json()) >= 10

    # 2. POST /programs & GET /programs & GET /programs/{id} & PATCH /programs/{id}
    p1 = prog_client.post(
        "/api/v1/programs",
        json={
            "program_code": "PRG-7A-01",
            "name": "Program Irigasi dan Ketahanan Pangan Tasikmalaya",
            "program_type": "infrastructure_program",
            "domains": ["food_security"],
            "activities": ["Rehabilitasi irigasi", "Pendampingan petani"],
            "locations": ["Kabupaten Tasikmalaya"],
            "target_population": ["Petani kecil"],
            "program_status": "active",
            "issue_ids": ["ISS-FOD-7A"],
            "raw_text": "Tujuan: Memperbaiki akses air irigasi desa.",
        },
    )
    assert p1.status_code == 200
    prog_id = p1.json()["program_id"]

    assert prog_client.get("/api/v1/programs").json()["total"] >= 1
    assert prog_client.get(f"/api/v1/programs/{prog_id}").status_code == 200
    upd = prog_client.patch(f"/api/v1/programs/{prog_id}", json={"capacity": 1200})
    assert upd.status_code == 200 and upd.json()["capacity"] == 1200

    # 3. POST /programs/{id}/extract & POST /programs/import & PATCH /programs/{id}/review
    ext = prog_client.post(f"/api/v1/programs/{prog_id}/extract")
    assert ext.status_code == 200
    imp = prog_client.post(
        "/api/v1/programs/import",
        json={
            "format": "json",
            "json_records": [
                {
                    "name": "Program Pasar Tani Desa",
                    "program_type": "economic_empowerment",
                    "domains": ["food_security"],
                    "activities": ["Penguatan akses pasar"],
                    "locations": ["Kabupaten Tasikmalaya"],
                    "program_status": "active",
                }
            ],
        },
    )
    assert imp.status_code == 200 and imp.json()["imported_count"] == 1

    prev = prog_client.patch(
        f"/api/v1/programs/{prog_id}/review",
        json={"decision": "approved", "reviewer_id": "prog-admin-1", "validation_status": "verified"},
    )
    assert prev.status_code == 200 and prev.json()["decision"] == "approved"

    # 4. Run RCA + Intervention Design then Program Matching
    rca_id = prog_client.post(
        "/api/v1/root-cause/analyze",
        json={"issue_id": "ISS-FOD-7A", "max_hops": 2, "require_approved_evidence": False},
    ).json()["analysis_id"]
    int_id = prog_client.post(
        "/api/v1/interventions/analyze",
        json={"issue_id": "ISS-FOD-7A", "root_cause_analysis_id": rca_id},
    ).json()["analysis_id"]

    # 5. POST /program-matching/analyze & sub-endpoints
    mat = prog_client.post(
        "/api/v1/program-matching/analyze",
        json={
            "issue_id": "ISS-FOD-7A",
            "root_cause_analysis_id": rca_id,
            "intervention_analysis_id": int_id,
            "location": "Kabupaten Tasikmalaya",
            "target_population": ["Petani kecil"],
        },
    )
    assert mat.status_code == 200
    rep = mat.json()
    analysis_id = rep["analysis_id"]
    assert len(rep["matches"]) >= 1
    assert len(rep["coverage_gaps"]) >= 1
    cand_id = rep["matches"][0]["candidate_id"]

    assert prog_client.get("/api/v1/program-matching/analyses").json()["total"] >= 1
    assert prog_client.get(f"/api/v1/program-matching/analyses/{analysis_id}").status_code == 200
    assert prog_client.get(f"/api/v1/program-matching/analyses/{analysis_id}/matches").status_code == 200
    assert prog_client.get(f"/api/v1/program-matching/analyses/{analysis_id}/gaps").status_code == 200
    assert prog_client.get(f"/api/v1/program-matching/analyses/{analysis_id}/overlaps").status_code == 200
    assert prog_client.get(f"/api/v1/program-matching/analyses/{analysis_id}/report").status_code == 200

    cmp_resp = prog_client.post(
        "/api/v1/program-matching/compare",
        json={"analysis_id": analysis_id, "program_ids": [prog_id], "ranked": True},
    )
    assert cmp_resp.status_code == 200 and len(cmp_resp.json()["rows"]) == 1

    mrev = prog_client.patch(
        f"/api/v1/program-matching/candidates/{cand_id}/review",
        json={"decision": "approved", "reviewer_id": "prog-admin-1", "validation_status": "reviewed"},
    )
    assert mrev.status_code == 200 and mrev.json()["decision"] == "approved"

    # Production auth guard check
    orig_env = prog_client.app.state.settings.app_env
    prog_client.app.state.settings.app_env = "production"
    try:
        blocked = prog_client.patch(
            f"/api/v1/programs/{prog_id}/review",
            json={"decision": "approved", "reviewer_id": "prog-admin-1"},
        )
        assert blocked.status_code == 403
        assert blocked.json()["error_code"] == "AUTHORIZATION_REQUIRED"
    finally:
        prog_client.app.state.settings.app_env = orig_env
