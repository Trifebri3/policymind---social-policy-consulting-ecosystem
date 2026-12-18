"""Integration tests verifying FastAPI contracts, CORS, X-Request-Id, file upload, and tenant isolation."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app


@pytest.fixture()
def integration_client(tmp_path: Path):
    settings = Settings(
        app_env="test",
        database_url=f"sqlite:///{(tmp_path / 'int_10a.db').as_posix()}",
        qdrant_use_in_memory=True,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        yield client


def test_cors_request_id_and_openapi_contract(integration_client: TestClient):
    resp = integration_client.get(
        "/api/v1/health",
        headers={"Origin": "http://localhost:5173", "X-Request-Id": "req-10a-trace"},
    )
    assert resp.status_code == 200
    assert resp.headers.get("x-request-id") == "req-10a-trace"
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:5173"

    openapi = integration_client.get("/openapi.json")
    assert openapi.status_code == 200
    assert len(openapi.json()["paths"]) >= 100


def test_document_upload_pagination_and_chunks(integration_client: TestClient):
    up = integration_client.post(
        "/api/v1/documents/upload",
        files={"file": ("policy_note.txt", b"Ketahanan pangan di Kabupaten Bandung perlu irigasi.", "text/plain")},
    )
    assert up.status_code == 200, up.text
    doc_id = up.json()["document"]["document_id"]

    lst = integration_client.get("/api/v1/documents?page=1&page_size=10")
    assert lst.status_code == 200
    assert lst.json()["total"] >= 1

    chunks = integration_client.get(f"/api/v1/documents/{doc_id}/chunks")
    assert chunks.status_code == 200
    assert chunks.json()["total"] >= 1


def test_workflow_synthesis_report_export_and_tenant_isolation(integration_client: TestClient):
    wf = integration_client.post(
        "/api/v1/workflows/analyses",
        json={
            "tenant_id": "tenant-10a",
            "project_id": "proj-10a",
            "problem_statement": "Kekeringan lahan pertanian di Kabupaten Garut.",
            "regency": "Kabupaten Garut",
            "domains": ["food_security"],
            "require_human_approval": False,
        },
    )
    assert wf.status_code == 200, wf.text
    run_id = wf.json()["run_id"]

    syn = integration_client.post(
        "/api/v1/synthesis/analyze",
        json={"workflow_run_id": run_id, "tenant_id": "tenant-10a"},
    )
    assert syn.status_code == 200, syn.text
    syn_id = syn.json()["synthesis_id"]

    deny = integration_client.get(
        f"/api/v1/synthesis/analyses/{syn_id}",
        headers={"X-Tenant-Id": "tenant-other"},
    )
    assert deny.status_code == 403
    assert deny.json()["error_code"] == "TENANT_ACCESS_DENIED"

    rpt = integration_client.post(
        "/api/v1/reports/generate",
        json={"synthesis_id": syn_id, "tenant_id": "tenant-10a"},
    )
    assert rpt.status_code == 200
    pdf = integration_client.get(
        f"/api/v1/reports/{rpt.json()['report_id']}/export?format=pdf",
        headers={"X-Tenant-Id": "tenant-10a"},
    )
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
