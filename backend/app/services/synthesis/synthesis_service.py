"""Orchestration service for Sprint 8B Decision Synthesis & Report Intelligence."""

from datetime import datetime, timezone
import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.repositories.orchestration_repository import OrchestrationRepository
from app.repositories.synthesis_repository import SynthesisRepository
from app.schemas.nlp.orchestration import OrchestrationState
from app.schemas.nlp.synthesis import (
    DecisionAlternativeSchema,
    DecisionFindingSchema,
    DecisionReportSchema,
    DecisionSynthesisSchema,
    EvidenceBundleItem,
    PaginatedSynthesesResponse,
    RecommendationSchema,
    ReportGenerateRequest,
    ReportReviewRequest,
    ReportReviewSchema,
    ReportVersionSchema,
    SynthesisAnalyzeRequest,
    UncertaintyItem,
    ContradictionItem,
)
from app.services.reports.exporter import export_report_to_docx, export_report_to_pdf
from app.services.synthesis.aggregator import aggregate_evidence
from app.services.synthesis.consistency import check_cross_agent_consistency
from app.services.synthesis.contradiction import detect_synthesis_contradictions
from app.services.synthesis.synthesizer import synthesize_decision
from app.services.synthesis.uncertainty import analyze_uncertainties_and_coverage


class SynthesisError(Exception):
    """Structured error raised by Sprint 8B Synthesis & Report services."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


class SynthesisService:
    """Runs Decision Synthesis, Report Generation, Versioning, Review, and PDF/DOCX Export."""

    def __init__(self, settings: Settings, db: Session) -> None:
        self.settings = settings
        self.db = db
        self.repo = SynthesisRepository(db)
        self.orch_repo = OrchestrationRepository(db)

    def analyze(self, req: SynthesisAnalyzeRequest) -> DecisionSynthesisSchema:
        run_rec = self.orch_repo.get_run(req.workflow_run_id)
        if run_rec is None:
            raise SynthesisError("WORKFLOW_RUN_NOT_FOUND", f"Workflow run '{req.workflow_run_id}' not found.", 404)
        if run_rec.tenant_id != req.tenant_id:
            raise SynthesisError(
                "TENANT_ACCESS_DENIED",
                f"Tenant '{req.tenant_id}' cannot synthesize workflow run '{req.workflow_run_id}'.",
                403,
            )

        state = OrchestrationState.model_validate(run_rec.state_json)
        evidence_bundle = aggregate_evidence(self.db, state)
        consistency = check_cross_agent_consistency(self.db, state, evidence_bundle)
        contradictions = detect_synthesis_contradictions(self.db, state, evidence_bundle)
        uncertainties, coverage = analyze_uncertainties_and_coverage(state, evidence_bundle)

        syn = synthesize_decision(
            db=self.db,
            state=state,
            evidence_bundle=evidence_bundle,
            consistency_checks=consistency,
            contradictions=contradictions,
            uncertainties=uncertainties,
            evidence_coverage=coverage,
        )
        self.repo.save_synthesis(syn, created_by=req.created_by)
        return syn

    def list_syntheses(
        self, page: int = 1, page_size: int = 20, tenant_id: str | None = None
    ) -> PaginatedSynthesesResponse:
        items, total = self.repo.list_syntheses(page=page, page_size=page_size, tenant_id=tenant_id)
        return PaginatedSynthesesResponse(items=items, total=total, page=page, page_size=page_size)

    def get_synthesis(self, synthesis_id: str, tenant_id: str | None = None) -> DecisionSynthesisSchema:
        rec = self.repo.get_synthesis(synthesis_id)
        if rec is None:
            raise SynthesisError("SYNTHESIS_NOT_FOUND", f"Synthesis '{synthesis_id}' not found.", 404)
        if tenant_id is not None and rec.tenant_id != tenant_id:
            raise SynthesisError("TENANT_ACCESS_DENIED", "Cross-tenant access denied.", 403)
        return DecisionSynthesisSchema.model_validate(rec.synthesis_json)

    def get_findings(self, synthesis_id: str, tenant_id: str | None = None) -> list[DecisionFindingSchema]:
        return self.get_synthesis(synthesis_id, tenant_id).findings

    def get_evidence(self, synthesis_id: str, tenant_id: str | None = None) -> list[EvidenceBundleItem]:
        return self.get_synthesis(synthesis_id, tenant_id).evidence_bundle

    def get_contradictions(self, synthesis_id: str, tenant_id: str | None = None) -> list[ContradictionItem]:
        return self.get_synthesis(synthesis_id, tenant_id).contradictions

    def get_uncertainties(self, synthesis_id: str, tenant_id: str | None = None) -> list[UncertaintyItem]:
        return self.get_synthesis(synthesis_id, tenant_id).uncertainties

    def get_alternatives(self, synthesis_id: str, tenant_id: str | None = None) -> list[DecisionAlternativeSchema]:
        return self.get_synthesis(synthesis_id, tenant_id).alternatives

    def get_recommendations(self, synthesis_id: str, tenant_id: str | None = None) -> list[RecommendationSchema]:
        return self.get_synthesis(synthesis_id, tenant_id).recommendations

    def generate_report(self, req: ReportGenerateRequest) -> DecisionReportSchema:
        syn = self.get_synthesis(req.synthesis_id, tenant_id=req.tenant_id)
        report = DecisionReportSchema(
            report_id=f"RPT-{uuid.uuid4().hex[:10].upper()}",
            synthesis_id=syn.synthesis_id,
            workflow_run_id=syn.workflow_run_id,
            tenant_id=syn.tenant_id,
            project_id=syn.project_id,
            title=req.title or f"Policy Intelligence Report ({syn.workflow_run_id})",
            report_version=1,
            review_status="pending_review",
            sections=syn.sections,
            findings=syn.findings,
            recommendations=syn.recommendations,
            contradictions=syn.contradictions,
            uncertainties=syn.uncertainties,
            evidence_bundle=syn.evidence_bundle,
            generated_by=req.generated_by,
            created_at=datetime.now(timezone.utc),
        )
        self.repo.save_report(report, change_summary=req.change_summary)
        return report

    def _get_report_rec(self, report_id: str, tenant_id: str | None = None):
        rec = self.repo.get_report(report_id)
        if rec is None:
            raise SynthesisError("REPORT_NOT_FOUND", f"Report '{report_id}' not found.", 404)
        if tenant_id is not None and rec.tenant_id != tenant_id:
            raise SynthesisError("TENANT_ACCESS_DENIED", "Cross-tenant access denied.", 403)
        return rec

    def get_report(self, report_id: str, tenant_id: str | None = None) -> DecisionReportSchema:
        rec = self._get_report_rec(report_id, tenant_id)
        return DecisionReportSchema.model_validate(rec.report_json)

    def list_reports(
        self, page: int = 1, page_size: int = 20, tenant_id: str | None = None
    ) -> dict:
        rows, total = self.repo.list_reports(page=page, page_size=page_size, tenant_id=tenant_id)
        return {
            "items": [
                {
                    "report_id": r.report_id,
                    "synthesis_id": r.synthesis_id,
                    "workflow_run_id": r.workflow_run_id,
                    "tenant_id": r.tenant_id,
                    "title": r.title,
                    "report_version": r.current_version,
                    "review_status": r.review_status,
                    "created_at": r.created_at.isoformat(),
                }
                for r in rows
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    def compare_report_versions(
        self, report_id: str, v1: int, v2: int, tenant_id: str | None = None
    ) -> dict:
        self._get_report_rec(report_id, tenant_id)
        snap1 = self.repo.get_report_version_snapshot(report_id, v1)
        snap2 = self.repo.get_report_version_snapshot(report_id, v2)
        if snap1 is None or snap2 is None:
            raise SynthesisError(
                "REPORT_VERSION_NOT_FOUND",
                f"One or both versions ({v1}, {v2}) not found for report '{report_id}'.",
                404,
            )
        j1 = snap1.report_snapshot_json
        j2 = snap2.report_snapshot_json
        return {
            "report_id": report_id,
            "v1": v1,
            "v2": v2,
            "v1_review_status": j1.get("review_status"),
            "v2_review_status": j2.get("review_status"),
            "v1_change_summary": snap1.change_summary,
            "v2_change_summary": snap2.change_summary,
            "findings_count_delta": len(j2.get("findings", [])) - len(j1.get("findings", [])),
            "sections_count_delta": len(j2.get("sections", [])) - len(j1.get("sections", [])),
        }

    def list_report_versions(self, report_id: str, tenant_id: str | None = None) -> list[ReportVersionSchema]:
        self._get_report_rec(report_id, tenant_id)
        return self.repo.list_report_versions(report_id)

    def review_report(
        self, report_id: str, req: ReportReviewRequest, tenant_id: str | None = None
    ) -> ReportReviewSchema:
        if self.settings.app_env == "production":
            raise SynthesisError(
                "AUTHORIZATION_REQUIRED",
                "Report review requires authenticated authorization in production.",
                403,
            )
        rec = self._get_report_rec(report_id, tenant_id)
        return self.repo.review_report(rec, req)

    def export_report(
        self, report_id: str, fmt: str, tenant_id: str | None = None
    ) -> tuple[bytes, str, str]:
        rep = self.get_report(report_id, tenant_id)
        if fmt == "pdf":
            return export_report_to_pdf(rep), "application/pdf", f"{report_id}.pdf"
        if fmt == "docx":
            return (
                export_report_to_docx(rep),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                f"{report_id}.docx",
            )
        raise SynthesisError("UNSUPPORTED_EXPORT_FORMAT", f"Format '{fmt}' not supported; use 'pdf' or 'docx'.", 400)
