"""Tests for expert validation audit trail and non-destructive model versioning (Sprint 5B)."""

from sqlalchemy import select

from app.db.models import SystemModelVersionRecord, SystemValidationRecord


def test_expert_review_and_model_versioning_preserve_history(st_client):
    resp = st_client.post(
        "/api/v1/system-thinking/analyze",
        json={"target_issue_id": "ISS-AGR", "max_hops": 4},
    )
    assert resp.status_code == 200
    data = resp.json()
    analysis_id = data["analysis_id"]
    var_id = data["variables"][0]["variable_id"]
    rel_id = data["relationships"][0]["relationship_id"]
    loop_id = (data["reinforcing_loops"] + data["balancing_loops"])[0]["loop_id"]

    # Review variable
    rv = st_client.patch(
        f"/api/v1/system-thinking/variables/{var_id}/review",
        json={
            "decision": "expert_validated",
            "reviewer_id": "expert-st-01",
            "reviewer_notes": "Confirmed system variable definition.",
        },
    )
    assert rv.status_code == 200
    assert rv.json()["decision"] == "expert_validated"

    # Review relationship
    rr = st_client.patch(
        f"/api/v1/system-thinking/relationships/{rel_id}/review",
        json={
            "decision": "needs_revision",
            "reviewer_id": "expert-st-01",
            "polarity": "positive",
            "delay_status": "estimated",
            "delay_value": 6.0,
            "delay_unit": "month",
        },
    )
    assert rr.status_code == 200
    assert rr.json()["new_state"]["validation_status"] == "needs_revision"

    # Review loop
    rl = st_client.patch(
        f"/api/v1/system-thinking/loops/{loop_id}/review",
        json={
            "decision": "rejected",
            "reviewer_id": "expert-st-01",
            "reviewer_notes": "Not active in local district.",
        },
    )
    assert rl.status_code == 200
    assert rl.json()["decision"] == "rejected"

    # Create new model version without overwriting version 1
    ver_resp = st_client.post(
        f"/api/v1/system-thinking/analyses/{analysis_id}/versions",
        json={"created_by": "expert-st-01", "change_summary": "Post-review v2 snapshot."},
    )
    assert ver_resp.status_code == 200
    assert ver_resp.json()["version_number"] == 2

    with st_client.app.state.db.session_factory() as db:
        vals = db.execute(
            select(SystemValidationRecord).where(SystemValidationRecord.analysis_id == analysis_id)
        ).scalars().all()
        assert len(vals) == 3

        vers = db.execute(
            select(SystemModelVersionRecord)
            .where(SystemModelVersionRecord.analysis_id == analysis_id)
            .order_by(SystemModelVersionRecord.version_number.asc())
        ).scalars().all()
        assert [v.version_number for v in vers] == [1, 2]
