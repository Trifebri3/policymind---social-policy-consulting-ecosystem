"""SQLAlchemy repository for Sprint 8B Decision Synthesis & Report Intelligence."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    DecisionReportRecord,
    DecisionSynthesisRecord,
    ReportReviewRecord,
    ReportVersionRecord,
)
from app.schemas.nlp.synthesis import (
    DecisionReportSchema,
    DecisionSynthesisSchema,
    ReportReviewRequest,
    ReportReviewSchema,
    ReportVersionSchema,
    SynthesisSummarySchema,
)


class SynthesisRepository:
    """Authoritative persistence layer for syntheses, versioned reports, and reviews."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save_synthesis(self, syn: DecisionSynthesisSchema, created_by: str) -> DecisionSynthesisRecord:
        rec = DecisionSynthesisRecord(
            synthesis_id=syn.synthesis_id,
            workflow_run_id=syn.workflow_run_id,
            tenant_id=syn.tenant_id,
            project_id=syn.project_id,
            synthesis_status="completed",
            is_partial=syn.is_partial,
            algorithm_version=syn.algorithm_version,
            synthesis_json=syn.model_dump(mode="json"),
            created_by=created_by,
        )
        self.db.add(rec)
        self.db.commit()
        self.db.refresh(rec)
        return rec

    def get_synthesis(self, synthesis_id: str) -> DecisionSynthesisRecord | None:
        return self.db.execute(
            select(DecisionSynthesisRecord).where(DecisionSynthesisRecord.synthesis_id == synthesis_id)
        ).scalar_one_or_none()

    def list_syntheses(
        self, page: int = 1, page_size: int = 20, tenant_id: str | None = None
    ) -> tuple[list[SynthesisSummarySchema], int]:
        stmt = select(DecisionSynthesisRecord)
        cnt_stmt = select(func.count(DecisionSynthesisRecord.id))
        if tenant_id:
            stmt = stmt.where(DecisionSynthesisRecord.tenant_id == tenant_id)
            cnt_stmt = cnt_stmt.where(DecisionSynthesisRecord.tenant_id == tenant_id)
        total = self.db.execute(cnt_stmt).scalar_one()
        rows = self.db.execute(
            stmt.order_by(DecisionSynthesisRecord.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
        items = [
            SynthesisSummarySchema(
                synthesis_id=r.synthesis_id,
                workflow_run_id=r.workflow_run_id,
                tenant_id=r.tenant_id,
                is_partial=r.is_partial,
                algorithm_version=r.algorithm_version,
                created_at=r.created_at,
            )
            for r in rows
        ]
        return items, total

    def save_report(
        self,
        report: DecisionReportSchema,
        *,
        change_summary: str,
    ) -> DecisionReportRecord:
        existing = self.get_report(report.report_id)
        if existing is None:
            rec = DecisionReportRecord(
                report_id=report.report_id,
                synthesis_id=report.synthesis_id,
                workflow_run_id=report.workflow_run_id,
                tenant_id=report.tenant_id,
                project_id=report.project_id,
                title=report.title,
                current_version=report.report_version,
                review_status=report.review_status,
                report_json=report.model_dump(mode="json"),
                generated_by=report.generated_by,
            )
            self.db.add(rec)
        else:
            rec = existing
            rec.current_version = report.report_version
            rec.review_status = report.review_status
            rec.report_json = report.model_dump(mode="json")

        self.db.add(
            ReportVersionRecord(
                version_id=f"RVER-{uuid.uuid4().hex[:10].upper()}",
                report_id=report.report_id,
                version_number=report.report_version,
                change_summary=change_summary,
                report_snapshot_json=report.model_dump(mode="json"),
                created_by=report.generated_by,
            )
        )
        self.db.commit()
        self.db.refresh(rec)
        return rec

    def get_report(self, report_id: str) -> DecisionReportRecord | None:
        return self.db.execute(
            select(DecisionReportRecord).where(DecisionReportRecord.report_id == report_id)
        ).scalar_one_or_none()

    def list_reports(
        self, page: int = 1, page_size: int = 20, tenant_id: str | None = None
    ) -> tuple[list[DecisionReportRecord], int]:
        stmt = select(DecisionReportRecord)
        if tenant_id is not None:
            stmt = stmt.where(DecisionReportRecord.tenant_id == tenant_id)
        rows = self.db.execute(stmt.order_by(DecisionReportRecord.created_at.desc())).scalars().all()
        start = (page - 1) * page_size
        return list(rows[start : start + page_size]), len(rows)

    def get_report_version_snapshot(self, report_id: str, version_number: int) -> ReportVersionRecord | None:
        return self.db.execute(
            select(ReportVersionRecord).where(
                ReportVersionRecord.report_id == report_id,
                ReportVersionRecord.version_number == version_number,
            )
        ).scalar_one_or_none()

    def list_report_versions(self, report_id: str) -> list[ReportVersionSchema]:
        rows = self.db.execute(
            select(ReportVersionRecord)
            .where(ReportVersionRecord.report_id == report_id)
            .order_by(ReportVersionRecord.version_number.asc())
        ).scalars().all()
        return [
            ReportVersionSchema(
                version_id=r.version_id,
                report_id=r.report_id,
                version_number=r.version_number,
                change_summary=r.change_summary,
                created_by=r.created_by,
                created_at=r.created_at,
            )
            for r in rows
        ]

    def review_report(self, report: DecisionReportRecord, req: ReportReviewRequest) -> ReportReviewSchema:
        reviewed_ver = report.current_version
        if req.decision == "approve":
            report.review_status = "approved"
        elif req.decision == "reject":
            report.review_status = "rejected"
        else:
            # request_revision creates a new version snapshot without overwriting approved history
            report.review_status = "revision_requested"
            new_ver = report.current_version + 1
            report.current_version = new_ver
            updated_json = dict(report.report_json)
            updated_json["report_version"] = new_ver
            updated_json["review_status"] = "revision_requested"
            report.report_json = updated_json
            self.db.add(
                ReportVersionRecord(
                    version_id=f"RVER-{uuid.uuid4().hex[:10].upper()}",
                    report_id=report.report_id,
                    version_number=new_ver,
                    change_summary=f"Revision requested by {req.reviewer_id}: {req.comments or ''}",
                    report_snapshot_json=updated_json,
                    created_by=req.reviewer_id,
                )
            )

        rev = ReportReviewRecord(
            review_id=f"RREV-{uuid.uuid4().hex[:10].upper()}",
            report_id=report.report_id,
            reviewer_id=req.reviewer_id,
            decision=req.decision,
            reviewed_version=reviewed_ver,
            comments=req.comments,
        )
        self.db.add(rev)
        self.db.commit()
        self.db.refresh(rev)
        return ReportReviewSchema(
            review_id=rev.review_id,
            report_id=rev.report_id,
            reviewer_id=rev.reviewer_id,
            decision=rev.decision,
            reviewed_version=rev.reviewed_version,
            comments=rev.comments,
            created_at=rev.created_at,
        )
