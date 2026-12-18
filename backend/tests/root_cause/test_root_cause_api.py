"""Integration tests for all 8 Sprint 5A Root Cause Analysis API endpoints."""

from sqlalchemy import select

from app.db.models import ExpertReviewRecord


def test_analyze_ambiguous_query_returns_selection_required(rca_client):
    resp = rca_client.post(
        "/api/v1/root-cause/analyze",
        json={"issue_query": "Ketahanan Pangan", "max_hops": 2},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "selection_required"
    assert len(data["ambiguous_candidates"]) == 2
    assert data["candidates"] == []


def test_analyze_validation_error_when_missing_issue(rca_client):
    resp = rca_client.post("/api/v1/root-cause/analyze", json={"max_hops": 2})
    assert resp.status_code == 422


def test_full_root_cause_workflow_and_endpoints(rca_client):
    # 1. POST /analyze
    resp = rca_client.post(
        "/api/v1/root-cause/analyze",
        json={
            "issue_id": "ISS-FOD-RUR",
            "geographic_scope": "Kabupaten Tasikmalaya",
            "max_hops": 3,
            "include_associations": True,
            "require_approved_evidence": False,
            "include_unreviewed_candidates": False,
            "ranking_profile": "balanced",
        },
    )
    assert resp.status_code == 200
    report = resp.json()
    assert report["status"] == "completed"
    analysis_id = report["analysis_id"]
    assert analysis_id.startswith("RCA-")
    assert len(report["candidates"]) >= 4
    # Unvalidated factor must be excluded in decision-support mode
    entity_ids = {c["entity_id"] for c in report["candidates"]}
    assert "CAU-UNV" not in entity_ids
    assert "CAU-LOG" in entity_ids
    assert "CAU-DST" in entity_ids

    # 2. GET /analyses
    list_resp = rca_client.get("/api/v1/root-cause/analyses?page=1&page_size=10")
    assert list_resp.status_code == 200
    list_data = list_resp.json()
    assert list_data["total"] >= 1
    assert any(item["analysis_id"] == analysis_id for item in list_data["items"])

    # 3. GET /analyses/{analysis_id}
    detail_resp = rca_client.get(f"/api/v1/root-cause/analyses/{analysis_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["analysis_id"] == analysis_id

    # 4. GET /analyses/{analysis_id}/candidates (paginated)
    cand_resp = rca_client.get(f"/api/v1/root-cause/analyses/{analysis_id}/candidates?page=1&page_size=2")
    assert cand_resp.status_code == 200
    cand_data = cand_resp.json()
    assert len(cand_data["items"]) == 2
    assert cand_data["total"] == len(report["candidates"])

    # 5. GET /analyses/{analysis_id}/evidence-gaps
    gaps_resp = rca_client.get(f"/api/v1/root-cause/analyses/{analysis_id}/evidence-gaps")
    assert gaps_resp.status_code == 200
    assert isinstance(gaps_resp.json(), list)

    # 6. GET /analyses/{analysis_id}/alternatives
    alts_resp = rca_client.get(f"/api/v1/root-cause/analyses/{analysis_id}/alternatives")
    assert alts_resp.status_code == 200
    assert len(alts_resp.json()) >= 2

    # 7. GET /analyses/{analysis_id}/report
    rep_resp = rca_client.get(f"/api/v1/root-cause/analyses/{analysis_id}/report")
    assert rep_resp.status_code == 200
    assert rep_resp.json()["algorithm_version"] == "rca-rule-based-5a-v1.0"

    # 8. PATCH /candidates/{candidate_id}/review
    target_cand_id = report["candidates"][0]["candidate_id"]
    rev_resp = rca_client.patch(
        f"/api/v1/root-cause/candidates/{target_cand_id}/review",
        json={
            "decision": "approved",
            "reviewer_id": "expert-01",
            "reviewer_notes": "Verified against regional survey.",
            "validation_status": "reviewed",
            "evidence_references": ["EVD-LOG"],
        },
    )
    assert rev_resp.status_code == 200
    rev_data = rev_resp.json()
    assert rev_data["candidate_id"] == target_cand_id
    assert rev_data["decision"] == "approved"
    assert rev_data["new_status"] == "approved"

    # Verify ExpertReviewRecord persisted in DB
    with rca_client.app.state.db.session_factory() as db:
        rows = db.execute(
            select(ExpertReviewRecord).where(ExpertReviewRecord.candidate_id == target_cand_id)
        ).scalars().all()
        assert len(rows) == 1
        assert rows[0].reviewer_id == "expert-01"


def test_review_blocked_in_production_without_auth(rca_client):
    resp = rca_client.post(
        "/api/v1/root-cause/analyze",
        json={"issue_id": "ISS-FOD-RUR", "max_hops": 2, "require_approved_evidence": False},
    )
    assert resp.status_code == 200
    cand_id = resp.json()["candidates"][0]["candidate_id"]

    # Simulate production environment
    original_env = rca_client.app.state.settings.app_env
    rca_client.app.state.settings.app_env = "production"
    try:
        rev_resp = rca_client.patch(
            f"/api/v1/root-cause/candidates/{cand_id}/review",
            json={"decision": "approved", "reviewer_id": "expert-01"},
        )
        assert rev_resp.status_code == 403
        assert rev_resp.json()["error_code"] == "AUTHORIZATION_REQUIRED"
    finally:
        rca_client.app.state.settings.app_env = original_env
