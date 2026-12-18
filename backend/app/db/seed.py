"""Idempotent MySQL seeder for POLICYMIND accounts and synthetic demonstration data."""

import hashlib
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.api.v1.auth import hash_password
from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.database import DatabaseManager
from app.db.models import (
    ConversationAttachmentRecord,
    ConversationMessageRecord,
    ConversationRecord,
    DecisionReportRecord,
    DecisionSynthesisRecord,
    DocumentChunkRecord,
    DocumentRecord,
    OrchestrationRunRecord,
    ReportVersionRecord,
    UserRecord,
)

logger = get_logger("policymind.db.seed")

ROLE_PERMISSIONS = {
    "organization_admin": [
        "overview:read",
        "projects:read",
        "projects:write",
        "knowledge:read",
        "knowledge:write",
        "knowledge:review",
        "intelligence:read",
        "intelligence:write",
        "policy:read",
        "programs:read",
        "reports:read",
        "reports:review",
        "admin:read",
        "admin:write",
    ],
    "researcher_analyst": [
        "overview:read",
        "projects:read",
        "knowledge:read",
        "knowledge:write",
        "intelligence:read",
        "intelligence:write",
        "policy:read",
        "programs:read",
        "reports:read",
    ],
    "viewer": ["overview:read", "projects:read", "reports:read"],
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def seed_users(db: Session) -> int:
    accounts = [
        {
            "user_id": "USR-ADMIN-01",
            "email": "admin@policymind.id",
            "full_name": "Administrator PolicyMind",
            "password": "admin123",
            "role": "organization_admin",
        },
        {
            "user_id": "USR-ANALYST-01",
            "email": "analyst@policymind.id",
            "full_name": "Analis Kebijakan Utama",
            "password": "analyst123",
            "role": "researcher_analyst",
        },
        {
            "user_id": "USR-VIEWER-01",
            "email": "viewer@policymind.id",
            "full_name": "Pengamat Kebijakan",
            "password": "viewer123",
            "role": "viewer",
        },
    ]

    created = 0
    for acc in accounts:
        existing = db.query(UserRecord).filter(UserRecord.email == acc["email"]).first()
        if existing is None:
            db.add(
                UserRecord(
                    user_id=acc["user_id"],
                    email=acc["email"],
                    full_name=acc["full_name"],
                    password_hash=hash_password(acc["password"]),
                    roles_json=[acc["role"]],
                    permissions_json=ROLE_PERMISSIONS[acc["role"]],
                    organization_id="ORG-POLICYMIND-01",
                    organization_name="PolicyMind NGO Workspace",
                    tenant_id="default_tenant",
                    is_active=True,
                )
            )
            created += 1
    db.flush()
    return created


def seed_synthetic_documents(db: Session) -> int:
    samples = [
        {
            "document_id": "DOC-SYNTH-BANDUNG-01",
            "filename": "kajian_banjir_hulu_citarum_synthetic.txt",
            "text": (
                "Laporan kajian sintetis risiko banjir berulang di Kabupaten Bandung. "
                "Alih fungsi lahan di hulu DAS Citarum dan sedimentasi sungai meningkatkan limpasan air hujan, "
                "sementara kapasitas drainase perkotaan belum sebanding dengan pertumbuhan permukiman."
            ),
        },
        {
            "document_id": "DOC-SYNTH-PANGAN-02",
            "filename": "ketahanan_pangan_jawa_barat_synthetic.txt",
            "text": (
                "Ringkasan sintetis ketahanan pangan pedesaan Jawa Barat. "
                "Variabilitas iklim dan kerusakan jaringan irigasi tersier memengaruhi produktivitas padi "
                "petani kecil serta stabilitas pasokan pangan lokal."
            ),
        },
    ]

    created = 0
    for s in samples:
        if db.query(DocumentRecord).filter(DocumentRecord.document_id == s["document_id"]).first():
            continue
        sha = hashlib.sha256(s["text"].encode("utf-8")).hexdigest()
        if db.query(DocumentRecord).filter(DocumentRecord.sha256 == sha).first():
            continue

        db.add(
            DocumentRecord(
                document_id=s["document_id"],
                filename=s["filename"],
                file_type="txt",
                mime_type="text/plain",
                file_size_bytes=len(s["text"].encode("utf-8")),
                sha256=sha,
                language="id",
                language_confidence=0.99,
                source_type="synthetic",
                validation_status="unvalidated",
                extraction_status="extracted",
                original_text=s["text"],
                normalized_text=s["text"],
                metadata_json={"record_origin": "synthetic", "note": "Dummy demonstration data"},
            )
        )
        db.add(
            DocumentChunkRecord(
                chunk_id=f"CHK-{s['document_id']}-01",
                document_id=s["document_id"],
                chunk_index=0,
                text=s["text"],
                original_text=s["text"],
                token_count_approx=len(s["text"].split()),
                tokenizer="whitespace",
            )
        )
        created += 1
    db.flush()
    return created


def seed_synthetic_analysis_and_conversations(db: Session) -> None:
    run_id = "ORCH-DEMO-BANDUNG"
    if db.query(OrchestrationRunRecord).filter(OrchestrationRunRecord.run_id == run_id).first() is None:
        state_payload = {
            "run_id": run_id,
            "tenant_id": "default_tenant",
            "project_id": "default_project",
            "workflow_version": "orch-langgraph-8a-v1.0",
            "problem_statement": "Mengapa banjir di Kabupaten Bandung terus berulang dan bagaimana strategi penanganannya?",
            "country": "Indonesia",
            "province": "Jawa Barat",
            "regency": "Kabupaten Bandung",
            "domains": ["climate", "environment", "governance"],
            "document_ids": ["DOC-SYNTH-BANDUNG-01"],
            "kg_node_ids": ["KG-FLOOD-01", "KG-DEFOREST-02", "KG-DRAINAGE-03", "KG-SEDIMENT-04"],
            "completed_nodes": [
                "research_agent",
                "document_agent",
                "nlp_agent",
                "graph_agent",
                "root_cause_agent",
                "system_thinking_agent",
                "policy_alignment_agent",
                "intervention_agent",
                "program_matching_agent",
                "portfolio_agent",
                "evaluation_agent",
            ],
            "failed_nodes": [],
            "blocked_nodes": [],
            "pending_reviews": ["REV-DEMO-01"],
            "errors": [],
            "artifact_refs": [
                {
                    "artifact_type": "root_cause_hypothesis",
                    "artifact_id": "RC-SYNTH-01",
                    "validation_status": "unvalidated",
                    "source_type": "synthetic",
                    "summary": "Alih fungsi lahan hulu DAS Citarum meningkatkan limpasan permukaan",
                },
                {
                    "artifact_type": "root_cause_hypothesis",
                    "artifact_id": "RC-SYNTH-02",
                    "validation_status": "unvalidated",
                    "source_type": "synthetic",
                    "summary": "Sedimentasi sungai & kapasitas drainase hilir belum memadai",
                },
                {
                    "artifact_type": "intervention_candidate",
                    "artifact_id": "INT-SYNTH-01",
                    "validation_status": "unvalidated",
                    "source_type": "synthetic",
                    "summary": "Restorasi vegetasi hulu & sumur resapan berbasis masyarakat",
                },
                {
                    "artifact_type": "intervention_candidate",
                    "artifact_id": "INT-SYNTH-02",
                    "validation_status": "unvalidated",
                    "source_type": "synthetic",
                    "summary": "Normalisasi drainase & sistem peringatan dini banjir",
                },
                {
                    "artifact_type": "sdg_alignment",
                    "artifact_id": "SDG-13-01",
                    "validation_status": "unvalidated",
                    "source_type": "synthetic",
                    "summary": "SDG 13 (Penanganan Perubahan Iklim) & SDG 11 (Kota Berkelanjutan)",
                },
                {
                    "artifact_type": "program_match",
                    "artifact_id": "PRG-SYNTH-01",
                    "validation_status": "unvalidated",
                    "source_type": "synthetic",
                    "summary": "Program Rehabilitasi DAS Terpadu",
                },
            ],
            "evidence_validation_warnings": [
                "DATA DUMMY/SYNTHETIC: Seluruh temuan awal berstatus unvalidated dan memerlukan verifikasi peninjau."
            ],
            "status": "completed",
            "current_step": "evaluation_agent",
        }
        db.add(
            OrchestrationRunRecord(
                run_id=run_id,
                tenant_id="default_tenant",
                project_id="default_project",
                workflow_version="orch-langgraph-8a-v1.0",
                problem_statement=state_payload["problem_statement"],
                status="completed",
                current_step="evaluation_agent",
                require_human_approval=False,
                approval_status="pending_review",
                state_json=state_payload,
                request_snapshot_json={"seed": "synthetic_v0.1"},
            )
        )
        db.flush()

    synth_id = "SYNTH-DEMO-BANDUNG"
    report_id = "REP-DEMO-BANDUNG"
    if db.query(DecisionSynthesisRecord).filter(DecisionSynthesisRecord.synthesis_id == synth_id).first() is None:
        db.add(
            DecisionSynthesisRecord(
                synthesis_id=synth_id,
                workflow_run_id=run_id,
                tenant_id="default_tenant",
                project_id="default_project",
                synthesis_status="completed",
                is_partial=False,
                algorithm_version="synth-v1.0",
                synthesis_json={
                    "synthesis_id": synth_id,
                    "workflow_run_id": run_id,
                    "summary": "Data demonstrasi (SYNTHETIC) analisis banjir berulang di Kabupaten Bandung.",
                },
                created_by="system_seeder",
            )
        )
        db.flush()

    if db.query(DecisionReportRecord).filter(DecisionReportRecord.report_id == report_id).first() is None:
        report_json = {
            "report_id": report_id,
            "synthesis_id": synth_id,
            "workflow_run_id": run_id,
            "tenant_id": "default_tenant",
            "project_id": "default_project",
            "title": "Draft Laporan Analisis: Banjir Berulang Kabupaten Bandung (SYNTHETIC)",
            "report_version": 1,
            "review_status": "pending_review",
            "generated_by": "system_seeder",
            "created_at": _utcnow().isoformat(),
            "sections": [
                {
                    "section_number": 1,
                    "section_key": "executive_summary",
                    "title": "Ringkasan Eksekutif",
                    "completeness": "complete",
                    "content": "CATATAN: Ini adalah data dummy/sintetis untuk demonstrasi. Banjir berulang di Kabupaten Bandung dipengaruhi oleh alih fungsi lahan hulu DAS Citarum dan keterbatasan kapasitas drainase hilir.",
                    "source_references": ["DOC-SYNTH-BANDUNG-01"],
                },
                {
                    "section_number": 2,
                    "section_key": "root_cause_and_interventions",
                    "title": "Analisis Akar Masalah & Rekomendasi Intervensi",
                    "completeness": "complete",
                    "content": "1) Restorasi vegetasi hulu & sumur resapan. 2) Normalisasi drainase & sistem peringatan dini.",
                    "source_references": ["DOC-SYNTH-BANDUNG-01"],
                },
            ],
        }
        db.add(
            DecisionReportRecord(
                report_id=report_id,
                synthesis_id=synth_id,
                workflow_run_id=run_id,
                tenant_id="default_tenant",
                project_id="default_project",
                title=report_json["title"],
                current_version=1,
                review_status="pending_review",
                report_json=report_json,
                generated_by="system_seeder",
            )
        )
        db.add(
            ReportVersionRecord(
                version_id="RVER-DEMO-01",
                report_id=report_id,
                version_number=1,
                change_summary="Initial synthetic demonstration draft",
                report_snapshot_json=report_json,
                created_by="system_seeder",
            )
        )
        db.flush()

    conv_id = "CONV-DEMO-BANDUNG"
    if db.query(ConversationRecord).filter(ConversationRecord.conversation_id == conv_id).first() is None:
        db.add(
            ConversationRecord(
                conversation_id=conv_id,
                tenant_id="default_tenant",
                project_id="default_project",
                user_id="USR-ADMIN-01",
                title="Analisis Banjir Berulang Kabupaten Bandung (Contoh)",
                status="active",
                context_json={
                    "country": "Indonesia",
                    "province": "Jawa Barat",
                    "regency": "Kabupaten Bandung",
                    "domains": ["climate", "environment", "governance"],
                    "document_ids": ["DOC-SYNTH-BANDUNG-01"],
                },
                active_run_id=run_id,
                active_report_id=report_id,
            )
        )
        db.add(
            ConversationAttachmentRecord(
                attachment_id="ATT-DEMO-01",
                conversation_id=conv_id,
                document_id="DOC-SYNTH-BANDUNG-01",
                filename="kajian_banjir_hulu_citarum_synthetic.txt",
                file_type="txt",
                extraction_status="extracted",
                chunk_count=1,
            )
        )
        db.add(
            ConversationMessageRecord(
                message_id="MSG-DEMO-01",
                conversation_id=conv_id,
                role="user",
                content="Mengapa banjir di Kabupaten Bandung terus berulang dan bagaimana strategi penanganannya?",
                intent="new_policy_analysis",
                metadata_json={},
            )
        )
        db.add(
            ConversationMessageRecord(
                message_id="MSG-DEMO-02",
                conversation_id=conv_id,
                role="assistant",
                content=(
                    "Analisis selesai untuk wilayah **Kabupaten Bandung** (**ORCH-DEMO-BANDUNG** — Data Contoh Sintetis).\n\n"
                    "Ringkasan hasil terstruktur:\n"
                    "• **11** tahap agen selesai dijalankan\n"
                    "• **6** artefak analisis (akar masalah, intervensi, SDGs, program)\n"
                    "• **4** simpul Knowledge Graph & **1** dokumen terkait\n\n"
                    "Anda dapat melihat graf interaktif dan mengunduh **Draft Laporan PDF/DOCX** di Panel Hasil sebelah kanan."
                ),
                intent="new_policy_analysis",
                metadata_json={"run_id": run_id, "report_id": report_id},
            )
        )
        db.flush()


def seed_all(db: Session) -> dict[str, int]:
    users_added = seed_users(db)
    docs_added = seed_synthetic_documents(db)
    seed_synthetic_analysis_and_conversations(db)
    db.commit()
    return {"users_added": users_added, "documents_added": docs_added}


def main() -> None:
    settings = get_settings()
    mgr = DatabaseManager(settings)
    mgr.create_tables()
    session = mgr.session_factory()
    try:
        result = seed_all(session)
        logger.info("Seed completed: %s", result)
        print("MySQL Seed completed:", result)
    finally:
        session.close()
        mgr.close()


if __name__ == "__main__":
    main()
