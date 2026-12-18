"""Integration tests for all Sprint 6A SDG, Policy, and Alignment API endpoints."""

from app.services.sdg.framework_importer import get_official_un_sdg_sample_payload


def test_full_sdg_policy_and_alignment_api_workflow(align_client):
    # 1. Import SDG Framework
    sdg_payload = get_official_un_sdg_sample_payload("UN-SDG-2015-v1").model_dump()
    imp = align_client.post("/api/v1/sdg/frameworks/import", json=sdg_payload)
    assert imp.status_code == 200
    assert imp.json()["framework_version"] == "UN-SDG-2015-v1"

    # 2. List Frameworks, Goals, Targets, Indicators
    fws = align_client.get("/api/v1/sdg/frameworks")
    assert fws.status_code == 200 and len(fws.json()) == 1

    goals = align_client.get("/api/v1/sdg/goals?framework_version=UN-SDG-2015-v1")
    assert goals.status_code == 200 and len(goals.json()) == 4
    sdg2_id = next(g["goal_id"] for g in goals.json() if g["goal_code"] == "SDG_02")

    targets = align_client.get(f"/api/v1/sdg/goals/{sdg2_id}/targets")
    assert targets.status_code == 200 and len(targets.json()) == 2
    t23_id = next(t["target_id"] for t in targets.json() if t["target_code"] == "2.3")

    inds = align_client.get(f"/api/v1/sdg/targets/{t23_id}/indicators")
    assert inds.status_code == 200 and inds.json()[0]["indicator_code"] == "2.3.1"

    # 3. Register & Extract Policy Document
    pol = align_client.post(
        "/api/v1/policies/documents",
        json={
            "title": "RPJMD Kabupaten Tasikmalaya 2022-2026",
            "document_type": "RPJMD",
            "issuing_authority": "Pemkab Tasikmalaya",
            "jurisdiction": "Kabupaten Tasikmalaya",
            "policy_level": "regency_municipal",
            "domain": "food_security",
            "effective_date": "2022-01-01",
            "expiry_date": "2026-12-31",
            "raw_text": "[Page 1]\nTujuan: Penguatan ketahanan pangan pedesaan bagi petani kecil.",
        },
    )
    assert pol.status_code == 200
    pol_id = pol.json()["policy_id"]

    ext = align_client.post(f"/api/v1/policies/documents/{pol_id}/extract")
    assert ext.status_code == 200
    assert ext.json()["extraction_status"] == "extracted"

    pol_list = align_client.get("/api/v1/policies/documents?country=Indonesia")
    assert pol_list.status_code == 200 and pol_list.json()["total"] == 1

    pol_det = align_client.get(f"/api/v1/policies/documents/{pol_id}")
    assert pol_det.status_code == 200 and len(pol_det.json()["provisions"]) >= 1

    # 4. Run Alignment Analysis
    aln = align_client.post(
        "/api/v1/alignment/analyze",
        json={
            "issue_id": "ISS-FOD",
            "country": "Indonesia",
            "province": "Jawa Barat",
            "regency": "Tasikmalaya",
            "domain_filters": ["food_security"],
            "framework_version": "UN-SDG-2015-v1",
        },
    )
    assert aln.status_code == 200
    rep = aln.json()
    analysis_id = rep["analysis_id"]
    assert analysis_id.startswith("ALN-")
    assert len(rep["sdg_alignments"]) >= 1
    assert len(rep["policy_alignments"]) >= 1
    # 8 independent dimensions preserved
    assert len(rep["policy_alignments"][0]["dimensions"]) == 8

    # 5. Query Alignment sub-endpoints
    assert align_client.get("/api/v1/alignment/analyses").status_code == 200
    assert align_client.get(f"/api/v1/alignment/analyses/{analysis_id}").status_code == 200
    assert align_client.get(f"/api/v1/alignment/analyses/{analysis_id}/sdg").status_code == 200
    assert align_client.get(f"/api/v1/alignment/analyses/{analysis_id}/policies").status_code == 200
    assert align_client.get(f"/api/v1/alignment/analyses/{analysis_id}/gaps").status_code == 200
    assert align_client.get(f"/api/v1/alignment/analyses/{analysis_id}/conflicts").status_code == 200
    assert align_client.get(f"/api/v1/alignment/analyses/{analysis_id}/report").status_code == 200

    # 6. Expert Review + Production Auth Check
    cand_id = rep["policy_alignments"][0]["candidate_id"]
    rev = align_client.patch(
        f"/api/v1/alignment/candidates/{cand_id}/review",
        json={
            "decision": "approved",
            "reviewer_id": "policy-expert-01",
            "reviewer_notes": "Confirmed alignment with RPJMD food security goal.",
            "validation_status": "reviewed",
        },
    )
    assert rev.status_code == 200
    assert rev.json()["decision"] == "approved"

    orig_env = align_client.app.state.settings.app_env
    align_client.app.state.settings.app_env = "production"
    try:
        blocked = align_client.patch(
            f"/api/v1/alignment/candidates/{cand_id}/review",
            json={"decision": "approved", "reviewer_id": "policy-expert-01"},
        )
        assert blocked.status_code == 403
        assert blocked.json()["error_code"] == "AUTHORIZATION_REQUIRED"
    finally:
        align_client.app.state.settings.app_env = orig_env
