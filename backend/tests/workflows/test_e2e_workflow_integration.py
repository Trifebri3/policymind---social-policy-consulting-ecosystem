"""End-to-end workflow, idempotency, human-in-the-loop, checkpoint retry, and tenant isolation tests (Sprint 10B)."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app
from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.schemas.nlp.programs import ProgramCreateRequest
from app.services.graph.graph_repository import InMemoryGraphRepository
from app.services.programs.program_ingestion import register_program
from app.services.sdg.framework_importer import (
    get_official_un_sdg_sample_payload,
    import_sdg_framework,
)


@pytest.fixture()
def e2e_client(tmp_path: Path):
    settings = Settings(
        app_env="test",
        database_url=f"sqlite:///{(tmp_path / 'e2e_10b.db').as_posix()}",
        qdrant_use_in_memory=True,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        repo = InMemoryGraphRepository()
        repo.upsert_node(
            GraphNodeSchema(
                id="ISS-10B",
                canonical_name="Kerentanan Pangan dan Risiko Banjir",
                node_type="Issue",
                domain="food_security",
                validation_status="approved",
                source_type="uploaded_document",
            )
        )
        repo.upsert_node(
            GraphNodeSchema(
                id="CAU-10B",
                canonical_name="Degradasi Irigasi Tersier",
                node_type="Cause",
                domain="food_security",
                validation_status="approved",
                source_type="uploaded_document",
            )
        )
        repo.upsert_relationship(
            GraphRelationshipSchema(
                relationship_id="REL-10B-1",
                source_node_id="CAU-10B",
                target_node_id="ISS-10B",
                relationship_type="MAY_CONTRIBUTE_TO",
                document_id="DOC-10B",
                evidence_id="EVD-10B",
                causal_status="reported_causal_claim",
                validation_status="approved",
            )
        )
        app.state.graph_repo = repo
        with app.state.db.session_factory() as db:
            import_sdg_framework(db, get_official_un_sdg_sample_payload("UN-SDG-2015-v1"))
            register_program(
                db,
                ProgramCreateRequest(
                    program_code="PRG-10B-01",
                    name="Rehabilitasi Irigasi Tersier Pedesaan",
                    program_type="infrastructure_program",
                    domains=["food_security"],
                    activities=["Normalisasi saluran irigasi"],
                    locations=["Kabupaten Tasikmalaya"],
                    program_status="active",
                    budget=4.5,
                    issue_ids=["ISS-10B"],
                ),
            )
        yield client


def test_full_e2e_workflow_synthesis_and_idempotency(e2e_client: TestClient):
    payload = {
        "tenant_id": "tenant-10b",
        "project_id": "proj-10b",
        "problem_statement": "Mengapa kerentanan pangan meningkat di Kabupaten Tasikmalaya?",
        "regency": "Kabupaten Tasikmalaya",
        "domains": ["food_security", "climate"],
        "document_texts": ["Degradasi irigasi tersier menurunkan produktivitas padi petani kecil."],
        "budget": 5.0,
        "require_human_approval": False,
        "idempotency_key": "idem-key-10b-001",
    }
    r1 = e2e_client.post("/api/v1/workflows/analyses", json=payload)
    assert r1.status_code == 200, r1.text
    run_id = r1.json()["run_id"]
    assert r1.json()["status"] == "completed"
    assert len(r1.json()["state"]["execution_logs"]) >= 9

    # Duplicate submission with same idempotency_key returns existing run_id
    r2 = e2e_client.post("/api/v1/workflows/analyses", json=payload)
    assert r2.status_code == 200
    assert r2.json()["run_id"] == run_id

    syn = e2e_client.post(
        "/api/v1/synthesis/analyze",
        json={"workflow_run_id": run_id, "tenant_id": "tenant-10b"},
    )
    assert syn.status_code == 200, syn.text
    rpt = e2e_client.post(
        "/api/v1/reports/generate",
        json={"synthesis_id": syn.json()["synthesis_id"], "tenant_id": "tenant-10b"},
    )
    assert rpt.status_code == 200
    pdf = e2e_client.get(
        f"/api/v1/reports/{rpt.json()['report_id']}/export?format=pdf",
        headers={"X-Tenant-Id": "tenant-10b"},
    )
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")


def test_human_approval_gate_cancel_retry_and_tenant_isolation(e2e_client: TestClient):
    paused = e2e_client.post(
        "/api/v1/workflows/analyses",
        json={
            "tenant_id": "tenant-hitl",
            "project_id": "proj-hitl",
            "problem_statement": "Kekeringan lahan pertanian di Kabupaten Garut.",
            "regency": "Kabupaten Garut",
            "domains": ["food_security"],
            "require_human_approval": True,
        },
    )
    assert paused.status_code == 200
    run_id = paused.json()["run_id"]
    assert paused.json()["status"] == "awaiting_human_approval"

    # Cross-tenant retry/approval denied
    deny_retry = e2e_client.post(
        f"/api/v1/workflows/analyses/{run_id}/retry",
        headers={"X-Tenant-Id": "tenant-other"},
    )
    assert deny_retry.status_code == 403
    assert deny_retry.json()["error_code"] == "TENANT_ACCESS_DENIED"

    # Approve and complete
    app_resp = e2e_client.post(
        f"/api/v1/workflows/analyses/{run_id}/reviews/gate",
        headers={"X-Tenant-Id": "tenant-hitl"},
        json={"decision": "approved", "reviewer_id": "expert-10b", "notes": "Verified."},
    )
    assert app_resp.status_code == 200
    assert app_resp.json()["decision"] == "approved"

    # Cancel and retry checkpoint recovery on a new run
    run2 = e2e_client.post(
        "/api/v1/workflows/analyses",
        json={
            "tenant_id": "tenant-hitl",
            "problem_statement": "Risiko banjir wilayah hilir.",
            "domains": ["climate"],
            "require_human_approval": True,
        },
    ).json()["run_id"]

    can = e2e_client.post(
        f"/api/v1/workflows/analyses/{run2}/cancel",
        headers={"X-Tenant-Id": "tenant-hitl"},
    )
    assert can.status_code == 200
    assert can.json()["status"] == "cancelled"

    retried = e2e_client.post(
        f"/api/v1/workflows/analyses/{run2}/retry",
        headers={"X-Tenant-Id": "tenant-hitl"},
    )
    assert retried.status_code == 200
    assert any(l["agent_name"] == "checkpoint_recovery" for l in retried.json()["state"]["execution_logs"])
