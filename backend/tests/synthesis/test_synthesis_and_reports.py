"""End-to-end tests for Sprint 8B Decision Synthesis & Report Intelligence."""

from datetime import datetime, timezone
import io
from pathlib import Path

from docx import Document as DocxDocument
from fastapi.testclient import TestClient
import fitz

from app.core.config import Settings
from app.db.models import (
    CandidateEvidenceLinkRecord,
    DocumentRecord,
    EvidenceRecord,
    OrchestrationRunRecord,
    RootCauseAnalysisRecord,
    RootCauseCandidateRecord,
)
from app.main import create_app
from app.schemas.nlp.orchestration import OrchestrationState


def _run_full_orchestration(client: TestClient, tenant_id: str = "tenant-kab-a") -> str:
    resp = client.post(
        "/api/v1/workflows/analyses",
        json={
            "tenant_id": tenant_id,
            "project_id": "proj-8b-1",
            "problem_statement": "Penurunan produktivitas pertanian dan risiko banjir di Kabupaten Tasikmalaya.",
            "regency": "Kabupaten Tasikmalaya",
            "domains": ["food_security", "climate"],
            "budget": 5.0,
            "require_human_approval": False,
        },
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["run_id"]


def test_complete_synthesis_and_sub_endpoints(synth_client: TestClient):
    run_id = _run_full_orchestration(synth_client)

    syn_resp = synth_client.post(
        "/api/v1/synthesis/analyze",
        json={"workflow_run_id": run_id, "tenant_id": "tenant-kab-a"},
    )
    assert syn_resp.status_code == 200, syn_resp.text
    syn = syn_resp.json()
    synthesis_id = syn["synthesis_id"]
    assert syn["workflow_run_id"] == run_id
    assert syn["tenant_id"] == "tenant-kab-a"
    assert len(syn["sections"]) >= 12
    assert len(syn["findings"]) >= 1
    assert len(syn["alternatives"]) >= 1
    assert len(syn["recommendations"]) >= 1
    assert syn["evidence_coverage"]["total_non_synthetic_citations"] >= 0

    list_resp = synth_client.get(
        "/api/v1/synthesis/analyses",
        headers={"X-Tenant-Id": "tenant-kab-a"},
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    get_resp = synth_client.get(
        f"/api/v1/synthesis/analyses/{synthesis_id}",
        headers={"X-Tenant-Id": "tenant-kab-a"},
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["synthesis_id"] == synthesis_id

    for sub in (
        "findings",
        "evidence",
        "contradictions",
        "uncertainties",
        "alternatives",
        "recommendations",
    ):
        sub_resp = synth_client.get(
            f"/api/v1/synthesis/analyses/{synthesis_id}/{sub}",
            headers={"X-Tenant-Id": "tenant-kab-a"},
        )
        assert sub_resp.status_code == 200
        assert isinstance(sub_resp.json(), list)


def test_partial_workflow_synthesis_reports_uncertainties(synth_client: TestClient):
    app = synth_client.app
    partial_id = "RUN-PARTIAL-8B"
    now = datetime.now(timezone.utc)
    state = OrchestrationState(
        run_id=partial_id,
        tenant_id="tenant-partial",
        project_id="proj-partial",
        problem_statement="Kekeringan lahan tadah hujan",
        regency="Kabupaten Garut",
        domains=["food_security"],
        status="failed",
        completed_nodes=["research_agent"],
        failed_nodes=["portfolio_optimization_agent"],
    )
    with app.state.db.session_factory() as db:
        db.add(
            OrchestrationRunRecord(
                run_id=partial_id,
                tenant_id="tenant-partial",
                project_id="proj-partial",
                workflow_version="orch-langgraph-8a-v1.0",
                status="failed",
                problem_statement="Kekeringan lahan tadah hujan",
                state_json=state.model_dump(mode="json"),
                created_at=now,
                updated_at=now,
            )
        )
        db.commit()

    resp = synth_client.post(
        "/api/v1/synthesis/analyze",
        json={"workflow_run_id": partial_id, "tenant_id": "tenant-partial"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert len(data["uncertainties"]) >= 1
    assert any(
        "partial" in u["description"].lower()
        or "missing" in u["description"].lower()
        or "failed" in u["description"].lower()
        or "evidence" in u["description"].lower()
        for u in data["uncertainties"]
    )


def test_synthetic_evidence_guard_and_contradiction_detection(synth_client: TestClient):
    app = synth_client.app
    run_id = "RUN-SYNTH-GUARD-8B"
    rca_id = "RCA-8B-GUARD"
    cand_id = "CAND-8B-GUARD"
    now = datetime.now(timezone.utc)
    with app.state.db.session_factory() as db:
        db.add(
            DocumentRecord(
                document_id="DOC-SYN-8B",
                filename="synthetic_dataset.txt",
                file_type="txt",
                mime_type="text/plain",
                file_size_bytes=120,
                sha256="b" * 64,
                language="id",
                source_type="synthetic",
                validation_status="unvalidated",
                extraction_status="extracted",
            )
        )
        db.add(
            EvidenceRecord(
                evidence_id="EVD-8B-SYN",
                document_id="DOC-SYN-8B",
                chunk_id="CHK-8B-1",
                quote_hash="c" * 64,
                quote_text="Survei sintetis menunjukkan akses air meningkat 15%.",
                source_type="synthetic",
            )
        )
        db.add(
            RootCauseAnalysisRecord(
                analysis_id=rca_id,
                issue_id="ISS-8B-AIR",
                issue_query="Akses air irigasi",
                resolved_issue_name="Akses air irigasi",
                algorithm_version="rca-v1",
                graph_snapshot_reference="snap-8b",
                report_json={
                    "contradictions": [
                        {
                            "claim_a": "Akses air irigasi meningkat",
                            "claim_b": "Akses air irigasi menurun",
                            "contradiction_type": "direct_contradiction",
                            "source_refs": ["DOC-REAL-1", "DOC-REAL-2"],
                            "description": "Laporan A dan Laporan B memiliki temuan berlawanan.",
                        }
                    ]
                },
            )
        )
        db.add(
            RootCauseCandidateRecord(
                candidate_id=cand_id,
                analysis_id=rca_id,
                entity_id="ENT-8B-1",
                factor_name="Infrastruktur saluran irigasi",
                factor_role="structural_driver_candidate",
                classification_rationale="Kandidat struktural utama.",
            )
        )
        db.add(
            CandidateEvidenceLinkRecord(
                link_id="LNK-8B-SUP",
                candidate_id=cand_id,
                evidence_id="EVD-8B-SUP",
                claim_id="CLM-8B-1",
                document_id="DOC-REAL-1",
                stance="supports",
                quote_text="Laporan A mencatat peningkatan akses air irigasi.",
                source_type="uploaded_document",
                validation_status="unvalidated",
            )
        )
        db.add(
            CandidateEvidenceLinkRecord(
                link_id="LNK-8B-CON",
                candidate_id=cand_id,
                evidence_id="EVD-8B-CON",
                claim_id="CLM-8B-2",
                document_id="DOC-REAL-2",
                stance="contradicts",
                quote_text="Laporan B mencatat penurunan akses air irigasi.",
                source_type="uploaded_document",
                validation_status="unvalidated",
            )
        )
        state = OrchestrationState(
            run_id=run_id,
            tenant_id="tenant-guard",
            project_id="proj-guard",
            problem_statement="Akses air irigasi",
            domains=["food_security"],
            status="completed",
            document_ids=["DOC-SYN-8B"],
            root_cause_analysis_id=rca_id,
            completed_nodes=["root_cause_agent", "program_matching_agent", "portfolio_agent"],
            created_at=now,
            updated_at=now,
        )
        db.add(
            OrchestrationRunRecord(
                run_id=run_id,
                tenant_id="tenant-guard",
                project_id="proj-guard",
                workflow_version="orch-langgraph-8a-v1.0",
                status="completed",
                problem_statement="Akses air irigasi",
                state_json=state.model_dump(mode="json"),
                created_at=now,
                updated_at=now,
            )
        )
        db.commit()

    resp = synth_client.post(
        "/api/v1/synthesis/analyze",
        json={"workflow_run_id": run_id, "tenant_id": "tenant-guard"},
    )
    assert resp.status_code == 200, resp.text
    syn = resp.json()

    syn_items = [e for e in syn["evidence_bundle"] if e["evidence_id"] == "EVD-8B-SYN"]
    assert len(syn_items) == 1
    assert syn_items[0]["is_synthetic"] is True
    assert syn_items[0]["validation_status"] != "approved"
    assert syn["evidence_coverage"]["total_synthetic_citations"] >= 1
    assert len(syn["contradictions"]) >= 1


def test_report_generation_versioning_review_and_exports(synth_client: TestClient):
    run_id = _run_full_orchestration(synth_client, tenant_id="tenant-rpt")
    syn = synth_client.post(
        "/api/v1/synthesis/analyze",
        json={"workflow_run_id": run_id, "tenant_id": "tenant-rpt"},
    ).json()

    rpt_resp = synth_client.post(
        "/api/v1/reports/generate",
        json={
            "synthesis_id": syn["synthesis_id"],
            "tenant_id": "tenant-rpt",
            "title": "Laporan Kebijakan Ketahanan Pangan Tasikmalaya",
        },
    )
    assert rpt_resp.status_code == 200, rpt_resp.text
    report = rpt_resp.json()
    report_id = report["report_id"]
    assert report["report_version"] == 1
    assert report["review_status"] == "pending_review"

    rev_resp = synth_client.patch(
        f"/api/v1/reports/{report_id}/review",
        headers={"X-Tenant-Id": "tenant-rpt"},
        json={
            "reviewer_id": "expert-policy-01",
            "decision": "request_revision",
            "comments": "Perlu tambahan catatan keterbatasan data curah hujan.",
        },
    )
    assert rev_resp.status_code == 200, rev_resp.text
    assert rev_resp.json()["decision"] == "request_revision"
    assert rev_resp.json()["reviewed_version"] == 1

    app_resp = synth_client.patch(
        f"/api/v1/reports/{report_id}/review",
        headers={"X-Tenant-Id": "tenant-rpt"},
        json={
            "reviewer_id": "expert-policy-02",
            "decision": "approve",
            "comments": "Siap untuk tinjauan pimpinan daerah.",
        },
    )
    assert app_resp.status_code == 200
    assert app_resp.json()["decision"] == "approve"
    assert app_resp.json()["reviewed_version"] == 2

    versions_resp = synth_client.get(
        f"/api/v1/reports/{report_id}/versions",
        headers={"X-Tenant-Id": "tenant-rpt"},
    )
    assert versions_resp.status_code == 200
    versions = versions_resp.json()
    assert [v["version_number"] for v in versions] == [1, 2]

    pdf_resp = synth_client.get(
        f"/api/v1/reports/{report_id}/export?format=pdf",
        headers={"X-Tenant-Id": "tenant-rpt"},
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")
    doc_pdf = fitz.open(stream=pdf_resp.content, filetype="pdf")
    assert doc_pdf.page_count >= 1
    doc_pdf.close()

    docx_resp = synth_client.get(
        f"/api/v1/reports/{report_id}/export?format=docx",
        headers={"X-Tenant-Id": "tenant-rpt"},
    )
    assert docx_resp.status_code == 200
    assert "wordprocessingml" in docx_resp.headers["content-type"]
    assert docx_resp.content.startswith(b"PK")
    doc_word = DocxDocument(io.BytesIO(docx_resp.content))
    assert any("Policy" in p.text or "Laporan" in p.text for p in doc_word.paragraphs)


def test_cross_tenant_isolation_and_production_review_guard(synth_client: TestClient, tmp_path: Path):
    run_id = _run_full_orchestration(synth_client, tenant_id="tenant-alpha")
    syn = synth_client.post(
        "/api/v1/synthesis/analyze",
        json={"workflow_run_id": run_id, "tenant_id": "tenant-alpha"},
    ).json()
    rpt = synth_client.post(
        "/api/v1/reports/generate",
        json={"synthesis_id": syn["synthesis_id"], "tenant_id": "tenant-alpha"},
    ).json()

    deny_syn = synth_client.get(
        f"/api/v1/synthesis/analyses/{syn['synthesis_id']}",
        headers={"X-Tenant-Id": "tenant-beta"},
    )
    assert deny_syn.status_code == 403
    assert deny_syn.json()["error_code"] == "TENANT_ACCESS_DENIED"

    deny_rpt = synth_client.get(
        f"/api/v1/reports/{rpt['report_id']}",
        headers={"X-Tenant-Id": "tenant-beta"},
    )
    assert deny_rpt.status_code == 403
    assert deny_rpt.json()["error_code"] == "TENANT_ACCESS_DENIED"

    prod_settings = Settings(
        app_env="production",
        database_url=f"sqlite:///{(tmp_path / 'prod_8b.db').as_posix()}",
        qdrant_use_in_memory=True,
    )
    prod_app = create_app(prod_settings)
    with TestClient(prod_app) as prod_client:
        prod_review = prod_client.patch(
            "/api/v1/reports/RPT-NONEXISTENT/review",
            json={"reviewer_id": "u", "decision": "approve"},
        )
        assert prod_review.status_code == 403
        assert prod_review.json()["error_code"] == "AUTHORIZATION_REQUIRED"
