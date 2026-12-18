"""Versioned UN SDG Taxonomy API endpoints (Sprint 6A)."""

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.nlp.alignment import (
    SDGFrameworkImportRequest,
    SDGFrameworkSchema,
    SDGGoalSchema,
    SDGIndicatorSchema,
    SDGTargetSchema,
)
from app.schemas.nlp.document import ErrorResponse
from app.services.sdg.framework_importer import SDGImportError, import_sdg_framework
from app.services.sdg.taxonomy_service import SDGTaxonomyService

router = APIRouter(prefix="/sdg", tags=["SDG Taxonomy"])


def _err(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.get("/frameworks", response_model=list[SDGFrameworkSchema], summary="List imported SDG framework versions")
def list_frameworks(db: Session = Depends(get_db)) -> list[SDGFrameworkSchema]:
    return SDGTaxonomyService(db).list_frameworks()


@router.post("/frameworks/import", response_model=SDGFrameworkSchema, summary="Idempotently import an SDG framework version")
def import_framework(payload: SDGFrameworkImportRequest, db: Session = Depends(get_db)):
    try:
        fw, _created = import_sdg_framework(db, payload)
        return fw
    except SDGImportError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/goals", response_model=list[SDGGoalSchema], summary="List SDG Goals")
def list_goals(
    framework_version: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[SDGGoalSchema]:
    return SDGTaxonomyService(db).list_goals(framework_version=framework_version)


@router.get("/goals/{goal_id}/targets", response_model=list[SDGTargetSchema], summary="List SDG Targets for a Goal")
def list_targets(goal_id: str, db: Session = Depends(get_db)):
    try:
        return SDGTaxonomyService(db).list_targets(goal_id)
    except SDGImportError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get(
    "/targets/{target_id}/indicators",
    response_model=list[SDGIndicatorSchema],
    summary="List SDG Indicators for a Target",
)
def list_indicators(target_id: str, db: Session = Depends(get_db)):
    try:
        return SDGTaxonomyService(db).list_indicators(target_id)
    except SDGImportError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)
