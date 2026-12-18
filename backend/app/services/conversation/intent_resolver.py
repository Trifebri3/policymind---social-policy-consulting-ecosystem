"""Deterministic + keyword-grounded Intent Resolver for PolicyMind Assistant."""

from app.schemas.conversation import IntentType


class IntentResolverService:
    """Classifies user messages into structured PolicyMind workflow intents."""

    def resolve(
        self,
        message: str,
        *,
        has_active_run: bool = False,
        has_attachments: bool = False,
        pending_clarification: str | None = None,
    ) -> IntentType:
        text = message.strip().lower()

        if pending_clarification and has_active_run:
            return "continue_existing_analysis"
        if pending_clarification and not has_active_run:
            return "new_policy_analysis"

        if any(k in text for k in ("buat laporan", "generate report", "export pdf", "ekspor pdf", "export docx", "unduh laporan", "draft laporan")):
            return "report_generation"

        if any(k in text for k in ("optimasi portofolio", "portfolio optimization", "alokasi anggaran", "anggaran terbaik", "budget allocation")):
            return "portfolio_optimization"

        if any(k in text for k in ("evaluasi program", "program matching", "cocokkan program", "program yang berjalan")):
            return "program_evaluation"

        if any(k in text for k in ("bandingkan kebijakan", "perbandingan kebijakan", "compare policy", "policy comparison")):
            return "policy_comparison"

        if any(k in text for k in ("rencana intervensi", "strategi intervensi", "rekomendasi intervensi", "intervention plan")):
            return "intervention_planning"

        if has_attachments and any(k in text for k in ("dokumen", "file", "lampiran", "pdf", "ringkas", "ekstrak", "analisis dokumen")):
            return "document_based_analysis"

        if has_active_run and any(
            k in text
            for k in (
                "apa saja",
                "mengapa hasil",
                "jelaskan",
                "bagaimana dengan",
                "berapa",
                "ringkasan",
                "explain",
                "what are",
                "why did",
                "summary",
            )
        ):
            return "follow_up_question"

        if any(k in text for k in ("akar masalah", "mengapa", "kenapa", "penyebab", "root cause", "sebab-akibat", "dampak")):
            return "continue_existing_analysis" if has_active_run else "root_cause_investigation"

        if has_active_run and len(text.split()) <= 12:
            return "follow_up_question"

        return "new_policy_analysis"
