"""ConversationService orchestrating chat, document attachments, LangGraph runs, and report snapshots."""

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import (
    ConversationAttachmentRecord,
    ConversationMessageRecord,
    ConversationRecord,
)
from app.schemas.conversation import (
    ConversationAttachmentSchema,
    ConversationCreateRequest,
    ConversationDetailSchema,
    ConversationMessageSchema,
    ConversationSummarySchema,
    ConversationUpdateRequest,
    IntentType,
    MessageCreateRequest,
    PaginatedConversationsResponse,
    SendMessageResponse,
)
from app.schemas.nlp.orchestration import OrchestrationRunRequest, OrchestrationRunResponse
from app.schemas.nlp.synthesis import ReportGenerateRequest, SynthesisAnalyzeRequest
from app.services.conversation.context_resolver import ContextResolverService
from app.services.conversation.intent_resolver import IntentResolverService
from app.services.graph.graph_repository import GraphRepository
from app.services.nlp_pipeline import DocumentIntelligenceService
from app.services.orchestration.orchestration_service import OrchestrationService
from app.services.synthesis.synthesis_service import SynthesisService


class ConversationError(Exception):
    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ConversationService:
    """Connects conversational UX to DocumentIntelligence, LangGraph Orchestration, and Synthesis."""

    def __init__(self, settings: Settings, db: Session, graph_repo: GraphRepository) -> None:
        self.settings = settings
        self.db = db
        self.graph_repo = graph_repo
        self.intent_resolver = IntentResolverService()
        self.context_resolver = ContextResolverService()
        self.doc_service = DocumentIntelligenceService(settings=settings, db=db)
        self.orch_service = OrchestrationService(settings=settings, db=db, graph_repo=graph_repo)
        self.synth_service = SynthesisService(settings=settings, db=db)

    def create_conversation(
        self,
        req: ConversationCreateRequest,
        *,
        tenant_id: str,
        user_id: str,
    ) -> ConversationSummarySchema:
        conv_id = f"CONV-{uuid.uuid4().hex[:10].upper()}"
        now = _utcnow()
        rec = ConversationRecord(
            conversation_id=conv_id,
            tenant_id=tenant_id,
            project_id=req.project_id,
            user_id=user_id,
            title=(req.title or "Percakapan Kebijakan Baru").strip()[:255],
            status="active",
            context_json=dict(req.initial_context),
            created_at=now,
            updated_at=now,
        )
        self.db.add(rec)
        self.db.commit()
        self.db.refresh(rec)
        return self._to_summary(rec)

    def list_conversations(
        self,
        *,
        tenant_id: str,
        project_id: str | None = None,
        status: str | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedConversationsResponse:
        q = self.db.query(ConversationRecord).filter(ConversationRecord.tenant_id == tenant_id)
        if project_id:
            q = q.filter(ConversationRecord.project_id == project_id)
        if status:
            q = q.filter(ConversationRecord.status == status)
        if search:
            q = q.filter(ConversationRecord.title.ilike(f"%{search}%"))

        total = q.count()
        rows = (
            q.order_by(ConversationRecord.updated_at.desc(), ConversationRecord.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return PaginatedConversationsResponse(
            items=[self._to_summary(r) for r in rows],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_conversation(self, conversation_id: str, *, tenant_id: str) -> ConversationDetailSchema:
        rec = self._get_owned_conversation(conversation_id, tenant_id=tenant_id)
        msgs = (
            self.db.query(ConversationMessageRecord)
            .filter(ConversationMessageRecord.conversation_id == conversation_id)
            .order_by(ConversationMessageRecord.id.asc())
            .all()
        )
        atts = (
            self.db.query(ConversationAttachmentRecord)
            .filter(ConversationAttachmentRecord.conversation_id == conversation_id)
            .order_by(ConversationAttachmentRecord.id.asc())
            .all()
        )
        summary = self._to_summary(rec)
        return ConversationDetailSchema(
            **summary.model_dump(),
            messages=[self._to_msg_schema(m) for m in msgs],
            attachments=[self._to_att_schema(a) for a in atts],
        )

    def update_conversation(
        self,
        conversation_id: str,
        req: ConversationUpdateRequest,
        *,
        tenant_id: str,
    ) -> ConversationSummarySchema:
        rec = self._get_owned_conversation(conversation_id, tenant_id=tenant_id)
        if req.title is not None:
            rec.title = req.title.strip()
        if req.status is not None:
            rec.status = req.status
        rec.updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(rec)
        return self._to_summary(rec)

    def attach_document(
        self,
        conversation_id: str,
        *,
        tenant_id: str,
        content: bytes,
        filename: str | None,
        declared_mime_type: str | None,
    ) -> ConversationAttachmentSchema:
        rec = self._get_owned_conversation(conversation_id, tenant_id=tenant_id)
        upload_res = self.doc_service.process_upload(
            content=content,
            filename=filename,
            declared_mime_type=declared_mime_type,
        )
        doc = upload_res.document

        att = ConversationAttachmentRecord(
            attachment_id=f"ATT-{uuid.uuid4().hex[:10].upper()}",
            conversation_id=conversation_id,
            document_id=doc.document_id,
            filename=doc.filename or filename or doc.document_id,
            file_type=doc.file_type,
            extraction_status=doc.extraction_status,
            chunk_count=doc.chunk_count,
            created_at=_utcnow(),
        )
        self.db.add(att)

        # Link document text into conversation context for downstream LangGraph runs
        chunks_res = self.doc_service.get_document_chunks(doc.document_id, page=1, page_size=5)
        extracted_texts = [c.original_text for c in chunks_res.items if c.original_text]

        ctx = dict(rec.context_json or {})
        doc_ids = list(ctx.get("document_ids") or [])
        if doc.document_id not in doc_ids:
            doc_ids.append(doc.document_id)
        ctx["document_ids"] = doc_ids

        doc_texts = list(ctx.get("document_texts") or [])
        if extracted_texts:
            doc_texts.append("\n".join(extracted_texts)[:4000])
        ctx["document_texts"] = doc_texts

        rec.context_json = ctx
        rec.updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(att)
        return self._to_att_schema(att)

    def send_message(
        self,
        conversation_id: str,
        req: MessageCreateRequest,
        *,
        tenant_id: str,
    ) -> SendMessageResponse:
        rec = self._get_owned_conversation(conversation_id, tenant_id=tenant_id)
        ctx = dict(rec.context_json or {})

        user_msg = self._save_message(conversation_id, "user", req.content)

        if rec.title in ("Percakapan Kebijakan Baru", "Percakapan Baru", "New Conversation"):
            rec.title = req.content.strip()[:80]

        has_attachments = len(ctx.get("document_ids") or []) > 0
        intent: IntentType = self.intent_resolver.resolve(
            req.content,
            has_active_run=bool(rec.active_run_id),
            has_attachments=has_attachments,
            pending_clarification=ctx.get("pending_clarification"),
        )

        # 1. Report generation intent
        if intent == "report_generation":
            return self._handle_report_generation(rec, user_msg, intent, req.language)

        # 2. Follow-up question on an existing run
        if intent == "follow_up_question" and rec.active_run_id:
            return self._handle_follow_up(rec, user_msg, intent, req.content, req.language)

        # 3. Resolve context & check adaptive clarification
        require_region = intent in (
            "new_policy_analysis",
            "root_cause_investigation",
            "document_based_analysis",
            "program_evaluation",
            "intervention_planning",
            "portfolio_optimization",
        )
        resolved = self.context_resolver.resolve(
            req.content,
            ctx,
            language=req.language,
            require_region=require_region,
            skip_clarification=req.skip_clarification,
        )
        rec.context_json = resolved.context
        rec.updated_at = _utcnow()

        if resolved.clarification_needed and resolved.clarification_question:
            assistant_msg = self._save_message(
                conversation_id,
                "assistant",
                resolved.clarification_question,
                intent=intent,
                metadata={"clarification_needed": True, "clarification_field": resolved.clarification_field},
            )
            self.db.commit()
            self.db.refresh(rec)
            return SendMessageResponse(
                conversation=self._to_summary(rec),
                user_message=self._to_msg_schema(user_msg),
                assistant_message=self._to_msg_schema(assistant_msg),
                intent=intent,
                clarification_needed=True,
                workflow_triggered=False,
                run_id=rec.active_run_id,
                report_id=rec.active_report_id,
            )

        # 4. Execute LangGraph Multi-Agent Orchestration
        run_req = OrchestrationRunRequest(
            problem_statement=str(resolved.context.get("problem_statement") or req.content),
            tenant_id=tenant_id,
            project_id=rec.project_id,
            country=str(resolved.context.get("country") or "Indonesia"),
            province=resolved.context.get("province"),
            regency=resolved.context.get("regency"),
            domains=list(resolved.context.get("domains") or ["governance"]),
            document_texts=list(resolved.context.get("document_texts") or []),
            budget=resolved.context.get("budget"),
            use_local_llm=req.use_local_llm,
            idempotency_key=f"conv-{conversation_id}-{user_msg.message_id}",
        )
        run_res = self.orch_service.run_workflow(run_req)
        rec.active_run_id = run_res.run_id
        rec.updated_at = _utcnow()

        summary_text, metrics = self._format_run_response(run_res, req.language)
        assistant_msg = self._save_message(
            conversation_id,
            "assistant",
            summary_text,
            intent=intent,
            metadata={
                "run_id": run_res.run_id,
                "workflow_status": run_res.status,
                "approval_status": run_res.approval_status,
                "metrics": metrics,
            },
        )
        self.db.commit()
        self.db.refresh(rec)

        return SendMessageResponse(
            conversation=self._to_summary(rec),
            user_message=self._to_msg_schema(user_msg),
            assistant_message=self._to_msg_schema(assistant_msg),
            intent=intent,
            clarification_needed=False,
            workflow_triggered=True,
            run_id=run_res.run_id,
            report_id=rec.active_report_id,
        )

    def generate_conversation_report(
        self,
        conversation_id: str,
        *,
        tenant_id: str,
        language: str = "id",
    ) -> dict[str, Any]:
        rec = self._get_owned_conversation(conversation_id, tenant_id=tenant_id)
        if not rec.active_run_id:
            raise ConversationError(
                "NO_ACTIVE_ANALYSIS",
                "Belum ada hasil analisis pada percakapan ini untuk dijadikan laporan."
                if language == "id"
                else "No completed analysis exists in this conversation yet.",
                status_code=400,
            )

        synth = self.synth_service.analyze(
            SynthesisAnalyzeRequest(workflow_run_id=rec.active_run_id, tenant_id=tenant_id)
        )
        report = self.synth_service.generate_report(
            ReportGenerateRequest(
                synthesis_id=synth.synthesis_id,
                tenant_id=tenant_id,
                title=f"Laporan Kebijakan: {rec.title}",
            )
        )
        rec.active_report_id = report.report_id
        rec.updated_at = _utcnow()
        self.db.commit()
        return report.model_dump(mode="json")

    def _handle_report_generation(
        self,
        rec: ConversationRecord,
        user_msg: ConversationMessageRecord,
        intent: IntentType,
        language: str,
    ) -> SendMessageResponse:
        if not rec.active_run_id:
            msg_text = (
                "Belum ada analisis yang dijalankan pada percakapan ini. Ceritakan persoalan kebijakan terlebih dahulu agar analisis dapat dijalankan sebelum membuat laporan."
                if language == "id"
                else "No analysis has been executed in this conversation yet. Describe a policy problem first before generating a report."
            )
            assistant_msg = self._save_message(rec.conversation_id, "assistant", msg_text, intent=intent)
            self.db.commit()
            return SendMessageResponse(
                conversation=self._to_summary(rec),
                user_message=self._to_msg_schema(user_msg),
                assistant_message=self._to_msg_schema(assistant_msg),
                intent=intent,
                workflow_triggered=False,
            )

        report_data = self.generate_conversation_report(
            rec.conversation_id, tenant_id=rec.tenant_id, language=language
        )
        report_id = str(report_data["report_id"])
        msg_text = (
            f"Draft Laporan Analisis Kebijakan berhasil disusun (**{report_id}**, versi {report_data.get('report_version', 1)}, status: **Draft**). Anda dapat meninjau atau mengunduh versi PDF dan DOCX melalui panel hasil di sebelah kanan."
            if language == "id"
            else f"Policy Analysis Draft Report generated (**{report_id}**, version {report_data.get('report_version', 1)}, status: **Draft**). You can review or export PDF and DOCX from the results panel."
        )
        assistant_msg = self._save_message(
            rec.conversation_id,
            "assistant",
            msg_text,
            intent=intent,
            metadata={"run_id": rec.active_run_id, "report_id": report_id},
        )
        self.db.commit()
        self.db.refresh(rec)
        return SendMessageResponse(
            conversation=self._to_summary(rec),
            user_message=self._to_msg_schema(user_msg),
            assistant_message=self._to_msg_schema(assistant_msg),
            intent=intent,
            workflow_triggered=False,
            run_id=rec.active_run_id,
            report_id=report_id,
        )

    def _handle_follow_up(
        self,
        rec: ConversationRecord,
        user_msg: ConversationMessageRecord,
        intent: IntentType,
        query: str,
        language: str,
    ) -> SendMessageResponse:
        run_res = self.orch_service.get_run(rec.active_run_id or "", tenant_id=rec.tenant_id)
        summary_text, metrics = self._format_run_response(run_res, language, follow_up_query=query)
        assistant_msg = self._save_message(
            rec.conversation_id,
            "assistant",
            summary_text,
            intent=intent,
            metadata={"run_id": run_res.run_id, "metrics": metrics},
        )
        rec.updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(rec)
        return SendMessageResponse(
            conversation=self._to_summary(rec),
            user_message=self._to_msg_schema(user_msg),
            assistant_message=self._to_msg_schema(assistant_msg),
            intent=intent,
            workflow_triggered=False,
            run_id=run_res.run_id,
            report_id=rec.active_report_id,
        )

    def _format_run_response(
        self,
        run_res: OrchestrationRunResponse,
        language: str,
        follow_up_query: str | None = None,
    ) -> tuple[str, dict[str, int]]:
        state = run_res.state
        artifacts = state.artifact_refs or []
        factors_count = len(state.kg_node_ids) + sum(1 for a in artifacts if "root_cause" in a.artifact_type or "system" in a.artifact_type)
        interventions_count = sum(1 for a in artifacts if "intervention" in a.artifact_type)
        programs_count = sum(1 for a in artifacts if "program" in a.artifact_type or "portfolio" in a.artifact_type)
        sdg_count = sum(1 for a in artifacts if "alignment" in a.artifact_type or "sdg" in a.artifact_type)

        metrics = {
            "completed_agents": len(state.completed_nodes),
            "artifacts": len(artifacts),
            "factors": factors_count,
            "interventions": interventions_count,
            "programs": programs_count,
            "sdgs": sdg_count,
            "documents": len(state.document_ids),
            "warnings": len(state.evidence_validation_warnings),
        }

        region = state.regency or state.province or state.country
        if follow_up_query:
            text = (
                f"Berdasarkan hasil analisis terstruktur (**{run_res.run_id}**) untuk wilayah **{region}**:\n"
                f"- Tahap agen selesai: **{len(state.completed_nodes)}**, menghasilkan **{len(artifacts)}** artefak terstruktur & **{len(state.document_ids)}** dokumen sumber.\n"
                f"- Status validasi: **{run_res.approval_status}** (catatan sistem: temuan otomatis tetap perlu verifikasi peninjau sebelum dijadikan keputusan resmi).\n"
                f"Silakan buka tab di Panel Hasil Analisis untuk melihat rincian grafik, bukti, dan rekomendasi."
                if language == "id"
                else f"Based on structured analysis (**{run_res.run_id}**) for **{region}**:\n"
                f"- Completed agents: **{len(state.completed_nodes)}**, producing **{len(artifacts)}** structured artifacts & **{len(state.document_ids)}** source documents.\n"
                f"- Validation status: **{run_res.approval_status}**.\n"
                f"Inspect the tabs in the Analysis Results Panel for detailed graphs, evidence, and recommendations."
            )
            return text, metrics

        text = (
            f"Analisis selesai untuk wilayah **{region}** (**{run_res.run_id}**).\n\n"
            f"Ringkasan hasil terstruktur:\n"
            f"• **{len(state.completed_nodes)}** tahap agen selesai dijalankan\n"
            f"• **{len(artifacts)}** artefak analisis (akar masalah, sistem, SDGs, intervensi, program)\n"
            f"• **{len(state.kg_node_ids)}** simpul Knowledge Graph & **{len(state.document_ids)}** dokumen terkait\n"
            f"• **{len(state.evidence_validation_warnings)}** catatan peringatan validasi bukti\n\n"
            f"Visualisasi peta masalah, grafik komponen aktual, bukti sumber, dan pembuatan **Draft Laporan PDF/DOCX** tersedia di Panel Hasil di sebelah kanan."
            if language == "id"
            else f"Analysis completed for **{region}** (**{run_res.run_id}**).\n\n"
            f"Structured summary:\n"
            f"• **{len(state.completed_nodes)}** agent stages completed\n"
            f"• **{len(artifacts)}** structured analysis artifacts (root cause, system thinking, SDGs, interventions, programs)\n"
            f"• **{len(state.kg_node_ids)}** Knowledge Graph nodes & **{len(state.document_ids)}** linked documents\n"
            f"• **{len(state.evidence_validation_warnings)}** evidence validation notices\n\n"
            f"Interactive visualizations, evidence provenance, and **Draft PDF/DOCX Report** export are ready in the Results Panel."
        )
        return text, metrics

    def _get_owned_conversation(self, conversation_id: str, *, tenant_id: str) -> ConversationRecord:
        rec = (
            self.db.query(ConversationRecord)
            .filter(ConversationRecord.conversation_id == conversation_id)
            .first()
        )
        if rec is None:
            raise ConversationError("CONVERSATION_NOT_FOUND", f"Conversation '{conversation_id}' not found.", 404)
        if rec.tenant_id != tenant_id:
            raise ConversationError("TENANT_FORBIDDEN", "Access denied for this organization tenant.", 403)
        return rec

    def _save_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        *,
        intent: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ConversationMessageRecord:
        msg = ConversationMessageRecord(
            message_id=f"MSG-{uuid.uuid4().hex[:10].upper()}",
            conversation_id=conversation_id,
            role=role,
            content=content,
            intent=intent,
            metadata_json=metadata or {},
            created_at=_utcnow(),
        )
        self.db.add(msg)
        self.db.flush()
        return msg

    def _to_summary(self, rec: ConversationRecord) -> ConversationSummarySchema:
        wf_status = None
        if rec.active_run_id:
            try:
                wf_status = self.orch_service.get_run(rec.active_run_id, tenant_id=rec.tenant_id).status
            except Exception:
                wf_status = None
        return ConversationSummarySchema(
            conversation_id=rec.conversation_id,
            tenant_id=rec.tenant_id,
            project_id=rec.project_id,
            user_id=rec.user_id,
            title=rec.title,
            status=rec.status,
            context=rec.context_json or {},
            active_run_id=rec.active_run_id,
            active_report_id=rec.active_report_id,
            workflow_status=wf_status,
            created_at=rec.created_at,
            updated_at=rec.updated_at,
        )

    def _to_msg_schema(self, m: ConversationMessageRecord) -> ConversationMessageSchema:
        return ConversationMessageSchema(
            message_id=m.message_id,
            conversation_id=m.conversation_id,
            role=m.role,  # type: ignore[arg-type]
            content=m.content,
            intent=m.intent,
            metadata=m.metadata_json or {},
            created_at=m.created_at,
        )

    def _to_att_schema(self, a: ConversationAttachmentRecord) -> ConversationAttachmentSchema:
        return ConversationAttachmentSchema(
            attachment_id=a.attachment_id,
            conversation_id=a.conversation_id,
            document_id=a.document_id,
            filename=a.filename,
            file_type=a.file_type,
            extraction_status=a.extraction_status,
            chunk_count=a.chunk_count,
            created_at=a.created_at,
        )
