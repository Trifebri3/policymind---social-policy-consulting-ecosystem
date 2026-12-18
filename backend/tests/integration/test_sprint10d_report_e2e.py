"""Sprint 10D End-to-End Report Export, Versioning, Comparison & Citation Integrity tests."""

import io
from pathlib import Path

from docx import Document as DocxDocument
from fastapi.testclient import TestClient
import fitz
import pytest

from app.core.config import Settings
from app.main import create_app
from app.services.graph.graph_repository import InMemoryGraphRepository


@pytest.fixture()
def rpt_e2e_client(tmp_path: Path):
    settings = Settings(
        app_env="test",
        database_url=f"sqlite:///{(tmp_path / 'e2e_10d.db').as_posix()}",
        qdrant_use_in_memory=True,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        app.state.graph_repo = InMemoryGraphRepository()
        yield client


def test_sprint10d_report_archive_version_comparison_and_exports(rpt_e2e_client: TestClient):
    wf = rpt_e2e_client.post(
        "/api/v1/workflows/analyses",
        json={
            "tenant_id": "tenant-10d",
            "project_id": "proj-10d",
            "problem_statement": "Analisis ketahanan pangan pedesaan dan risiko banjir.",
            "domains": ["food_security", "climate"],
            "document_texts": ["Irigasi tersier meningkatkan hasil panen padi."],
            "require_human_approval": False,
        },
    )
    assert wf.status_code == 200
    run_id = wf.json()["run_id"]

    syn = rpt_e2e_client.post(
        "/api/v1/synthesis/analyze",
        json={"workflow_run_id": run_id, "tenant_id": "tenant-10d"},
    )
    assert syn.status_code == 200

    rpt = rpt_e2e_client.post(
        "/api/v1/reports/generate",
        json={
            "synthesis_id": syn.json()["synthesis_id"],
            "tenant_id": "tenant-10d",
            "title": "Laporan Keputusan Ketahanan Pangan 10D",
        },
    )
    assert rpt.status_code == 200
    report_id = rpt.json()["report_id"]

    # Request revision -> creates v2
    rev = rpt_e2e_client.patch(
        f"/api/v1/reports/{report_id}/review",
        headers={"X-Tenant-Id": "tenant-10d"},
        json={"decision": "request_revision", "reviewer_id": "rev-1", "comments": "Tambahkan catatan bukti."},
    )
    assert rev.status_code == 200

    # Approve v2
    app_rev = rpt_e2e_client.patch(
        f"/api/v1/reports/{report_id}/review",
        headers={"X-Tenant-Id": "tenant-10d"},
        json={"decision": "approve", "reviewer_id": "rev-2", "comments": "Disetujui."},
    )
    assert app_rev.status_code == 200

    # Archive listing
    arch = rpt_e2e_client.get("/api/v1/reports", headers={"X-Tenant-Id": "tenant-10d"})
    assert arch.status_code == 200
    assert arch.json()["total"] == 1
    assert arch.json()["items"][0]["report_version"] == 2
    assert arch.json()["items"][0]["review_status"] == "approved"

    # Version comparison
    cmp = rpt_e2e_client.get(
        f"/api/v1/reports/{report_id}/versions/compare?v1=1&v2=2",
        headers={"X-Tenant-Id": "tenant-10d"},
    )
    assert cmp.status_code == 200
    assert cmp.json()["v1_review_status"] == "pending_review"
    assert cmp.json()["v2_review_status"] == "revision_requested"

    # PDF & DOCX Exports
    pdf = rpt_e2e_client.get(
        f"/api/v1/reports/{report_id}/export?format=pdf",
        headers={"X-Tenant-Id": "tenant-10d"},
    )
    assert pdf.status_code == 200
    doc_pdf = fitz.open(stream=pdf.content, filetype="pdf")
    assert doc_pdf.page_count >= 1
    doc_pdf.close()

    docx = rpt_e2e_client.get(
        f"/api/v1/reports/{report_id}/export?format=docx",
        headers={"X-Tenant-Id": "tenant-10d"},
    )
    assert docx.status_code == 200
    doc_word = DocxDocument(io.BytesIO(docx.content))
    assert any("Laporan Keputusan Ketahanan Pangan 10D" in p.text for p in doc_word.paragraphs)

    # Cross-tenant isolation
    deny = rpt_e2e_client.get(
        f"/api/v1/reports/{report_id}/versions/compare?v1=1&v2=2",
        headers={"X-Tenant-Id": "tenant-other"},
    )
    assert deny.status_code == 403
