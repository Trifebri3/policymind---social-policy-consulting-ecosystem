"""Unit and integration tests for Conversational Policy Assistant (Asisten Kebijakan)."""

from fastapi.testclient import TestClient


def test_conversation_lifecycle_and_tenant_isolation(client: TestClient) -> None:
    # 1. Create conversation
    create_res = client.post(
        "/api/v1/conversations",
        json={"title": "Analisis Banjir Awal", "project_id": "PRJ-01"},
        headers={"X-Tenant-Id": "tenant_a", "X-User-Id": "user_1"},
    )
    assert create_res.status_code == 200
    conv = create_res.json()
    conv_id = conv["conversation_id"]
    assert conv["tenant_id"] == "tenant_a"
    assert conv["status"] == "active"

    # 2. List conversations scoped to tenant_a
    list_res = client.get("/api/v1/conversations", headers={"X-Tenant-Id": "tenant_a"})
    assert list_res.status_code == 200
    assert any(item["conversation_id"] == conv_id for item in list_res.json()["items"])

    # 3. Cross-tenant access must be denied (403)
    cross_res = client.get(f"/api/v1/conversations/{conv_id}", headers={"X-Tenant-Id": "tenant_b"})
    assert cross_res.status_code == 403

    # 4. Rename and archive
    patch_res = client.patch(
        f"/api/v1/conversations/{conv_id}",
        json={"title": "Analisis Banjir Bandung", "status": "archived"},
        headers={"X-Tenant-Id": "tenant_a"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["title"] == "Analisis Banjir Bandung"
    assert patch_res.json()["status"] == "archived"


def test_clarification_flow_then_workflow_and_report_export(client: TestClient) -> None:
    conv_id = client.post(
        "/api/v1/conversations",
        json={"project_id": "PRJ-FLOOD"},
        headers={"X-Tenant-Id": "tenant_a"},
    ).json()["conversation_id"]

    # 1. Message without region triggers 1 adaptive clarification question (does not run full workflow)
    msg1 = client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"content": "Mengapa banjir di wilayah ini terus berulang?", "language": "id"},
        headers={"X-Tenant-Id": "tenant_a"},
    )
    assert msg1.status_code == 200
    d1 = msg1.json()
    assert d1["clarification_needed"] is True
    assert d1["workflow_triggered"] is False
    assert d1["run_id"] is None

    # 2. User answers with region -> triggers real LangGraph orchestration workflow
    msg2 = client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"content": "Kabupaten Bandung", "language": "id"},
        headers={"X-Tenant-Id": "tenant_a"},
    )
    assert msg2.status_code == 200
    d2 = msg2.json()
    assert d2["clarification_needed"] is False
    assert d2["workflow_triggered"] is True
    assert d2["run_id"].startswith("ORCH-")

    # 3. Follow-up question uses existing run without starting a new workflow
    msg3 = client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"content": "Apa saja temuan utamanya?", "language": "id"},
        headers={"X-Tenant-Id": "tenant_a"},
    )
    assert msg3.status_code == 200
    d3 = msg3.json()
    assert d3["intent"] == "follow_up_question"
    assert d3["workflow_triggered"] is False
    assert d3["run_id"] == d2["run_id"]

    # 4. Generate Draft Report & export PDF and DOCX
    rep_res = client.post(
        f"/api/v1/conversations/{conv_id}/reports",
        headers={"X-Tenant-Id": "tenant_a"},
    )
    assert rep_res.status_code == 200
    report_id = rep_res.json()["report_id"]
    assert rep_res.json()["review_status"] == "pending_review"

    pdf_res = client.get(
        f"/api/v1/reports/{report_id}/export?format=pdf",
        headers={"X-Tenant-Id": "tenant_a"},
    )
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"].startswith("application/pdf")

    docx_res = client.get(
        f"/api/v1/reports/{report_id}/export?format=docx",
        headers={"X-Tenant-Id": "tenant_a"},
    )
    assert docx_res.status_code == 200
    assert "wordprocessingml" in docx_res.headers["content-type"]


def test_document_attachment_in_conversation(client: TestClient) -> None:
    conv_id = client.post(
        "/api/v1/conversations",
        json={"project_id": "PRJ-DOC"},
        headers={"X-Tenant-Id": "tenant_a"},
    ).json()["conversation_id"]

    att_res = client.post(
        f"/api/v1/conversations/{conv_id}/attachments",
        files={"file": ("kajian_banjir.txt", b"Deforestasi di hulu Kabupaten Bandung meningkatkan risiko banjir.", "text/plain")},
        headers={"X-Tenant-Id": "tenant_a"},
    )
    assert att_res.status_code == 200
    att = att_res.json()
    assert att["filename"] == "kajian_banjir.txt"
    assert att["extraction_status"] == "extracted"
    assert att["chunk_count"] >= 1
