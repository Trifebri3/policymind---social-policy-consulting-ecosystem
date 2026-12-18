"""Decision Reports API endpoints (Sprint 8B)."""

from fastapi import APIRouter, Depends, Header, Query, Response

from app.api.v1.orchestration import _err
from app.api.v1.synthesis import get_synthesis_service
from app.schemas.nlp.synthesis import (
    DecisionReportSchema,
    ReportGenerateRequest,
    ReportReviewRequest,
    ReportReviewSchema,
    ReportVersionSchema,
)
from app.services.synthesis.synthesis_service import SynthesisError, SynthesisService

router = APIRouter(prefix="/reports", tags=["Decision Reports"])


@router.post(
    "/generate",
    response_model=DecisionReportSchema,
    summary="Generate a structured Policy Intelligence Report from a synthesis",
)
def generate_report(
    payload: ReportGenerateRequest,
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    effective_req = (
        payload.model_copy(update={"tenant_id": x_tenant_id})
        if x_tenant_id is not None and payload.tenant_id == "default"
        else payload
    )
    try:
        return service.generate_report(effective_req)
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "",
    summary="List decision reports",
)
def list_reports(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    return service.list_reports(page=page, page_size=page_size, tenant_id=x_tenant_id)


@router.get(
    "/{report_id}/versions/compare",
    summary="Compare two versions of a decision report",
)
def compare_report_versions(
    report_id: str,
    v1: int = Query(..., ge=1),
    v2: int = Query(..., ge=1),
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    try:
        return service.compare_report_versions(report_id, v1=v1, v2=v2, tenant_id=x_tenant_id)
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/{report_id}",
    response_model=DecisionReportSchema,
    summary="Get a decision report",
)
def get_report(
    report_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    try:
        return service.get_report(report_id, tenant_id=x_tenant_id)
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/{report_id}/versions",
    response_model=list[ReportVersionSchema],
    summary="List version history of a decision report",
)
def list_report_versions(
    report_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    try:
        return service.list_report_versions(report_id, tenant_id=x_tenant_id)
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.patch(
    "/{report_id}/review",
    response_model=ReportReviewSchema,
    summary="Submit human review for a decision report",
)
def review_report(
    report_id: str,
    payload: ReportReviewRequest,
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    try:
        return service.review_report(report_id, payload, tenant_id=x_tenant_id)
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/{report_id}/export",
    summary="Export a decision report as PDF or DOCX",
)
def export_report(
    report_id: str,
    format: str = Query(default="pdf"),
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    try:
        content, media_type, filename = service.export_report(
            report_id=report_id,
            fmt=format,
            tenant_id=x_tenant_id,
        )
        return Response(
            content=content,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)
