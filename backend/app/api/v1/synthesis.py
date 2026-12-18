"""Decision Synthesis API endpoints (Sprint 8B)."""

from fastapi import APIRouter, Depends, Header, Query, Request
from sqlalchemy.orm import Session

from app.api.v1.orchestration import _err
from app.core.config import Settings
from app.db.database import get_db
from app.schemas.nlp.synthesis import (
    ContradictionItem,
    DecisionAlternativeSchema,
    DecisionFindingSchema,
    DecisionSynthesisSchema,
    EvidenceBundleItem,
    PaginatedSynthesesResponse,
    RecommendationSchema,
    SynthesisAnalyzeRequest,
    UncertaintyItem,
)
from app.services.synthesis.synthesis_service import SynthesisError, SynthesisService

router = APIRouter(prefix="/synthesis", tags=["Decision Synthesis"])


def get_synthesis_service(
    request: Request,
    db: Session = Depends(get_db),
) -> SynthesisService:
    settings: Settings = request.app.state.settings
    return SynthesisService(settings=settings, db=db)


@router.post(
    "/analyze",
    response_model=DecisionSynthesisSchema,
    summary="Synthesize multi-agent outputs into a decision synthesis",
)
def analyze_synthesis(
    payload: SynthesisAnalyzeRequest,
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    effective_req = (
        payload.model_copy(update={"tenant_id": x_tenant_id})
        if x_tenant_id is not None and payload.tenant_id == "default"
        else payload
    )
    try:
        return service.analyze(effective_req)
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses",
    response_model=PaginatedSynthesesResponse,
    summary="List decision syntheses",
)
def list_syntheses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
) -> PaginatedSynthesesResponse:
    return service.list_syntheses(page=page, page_size=page_size, tenant_id=x_tenant_id)


@router.get(
    "/analyses/{synthesis_id}",
    response_model=DecisionSynthesisSchema,
    summary="Get decision synthesis details",
)
def get_synthesis(
    synthesis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    try:
        return service.get_synthesis(synthesis_id, tenant_id=x_tenant_id)
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{synthesis_id}/findings",
    response_model=list[DecisionFindingSchema],
    summary="Get structured findings for a decision synthesis",
)
def get_synthesis_findings(
    synthesis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    try:
        return service.get_findings(synthesis_id, tenant_id=x_tenant_id)
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{synthesis_id}/evidence",
    response_model=list[EvidenceBundleItem],
    summary="Get aggregated evidence items for a decision synthesis",
)
def get_synthesis_evidence(
    synthesis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    try:
        return service.get_evidence(synthesis_id, tenant_id=x_tenant_id)
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{synthesis_id}/contradictions",
    response_model=list[ContradictionItem],
    summary="Get detected contradictions for a decision synthesis",
)
def get_synthesis_contradictions(
    synthesis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    try:
        return service.get_contradictions(synthesis_id, tenant_id=x_tenant_id)
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{synthesis_id}/uncertainties",
    response_model=list[UncertaintyItem],
    summary="Get uncertainty items for a decision synthesis",
)
def get_synthesis_uncertainties(
    synthesis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    try:
        return service.get_uncertainties(synthesis_id, tenant_id=x_tenant_id)
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{synthesis_id}/alternatives",
    response_model=list[DecisionAlternativeSchema],
    summary="Get decision alternatives and trade-offs for a decision synthesis",
)
def get_synthesis_alternatives(
    synthesis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    try:
        return service.get_alternatives(synthesis_id, tenant_id=x_tenant_id)
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/analyses/{synthesis_id}/recommendations",
    response_model=list[RecommendationSchema],
    summary="Get recommendations with explanations for a decision synthesis",
)
def get_synthesis_recommendations(
    synthesis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: SynthesisService = Depends(get_synthesis_service),
):
    try:
        return service.get_recommendations(synthesis_id, tenant_id=x_tenant_id)
    except SynthesisError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)
