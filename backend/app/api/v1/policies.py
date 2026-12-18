"""National & Regional Policy Repository API endpoints (Sprint 6A)."""

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.repositories.policy_repository import PolicyRepository
from app.schemas.nlp.alignment import (
    PaginatedPolicyDocumentsResponse,
    PolicyDocumentCreateRequest,
    PolicyDocumentSchema,
)
from app.schemas.nlp.document import ErrorResponse
from app.services.policy.policy_extractor import extract_policy_structure
from app.services.policy.policy_ingestion import register_policy_document
from app.services.policy.policy_status_resolver import resolve_policy_status

router = APIRouter(prefix="/policies", tags=["Policy Repository"])


def _err(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.post("/documents", response_model=PolicyDocumentSchema, summary="Register a policy document")
def create_policy_document(
    payload: PolicyDocumentCreateRequest,
    db: Session = Depends(get_db),
) -> PolicyDocumentSchema:
    return register_policy_document(db, payload)


@router.post(
    "/documents/{policy_id}/extract",
    response_model=PolicyDocumentSchema,
    summary="Extract structured provisions and indicators from a policy document",
)
def extract_policy(policy_id: str, db: Session = Depends(get_db)):
    res = extract_policy_structure(db, policy_id)
    if res is None:
        return _err(404, "POLICY_NOT_FOUND", f"Policy document '{policy_id}' not found.")
    return res


@router.get("/documents", response_model=PaginatedPolicyDocumentsResponse, summary="List policy documents")
def list_policy_documents(
    country: str | None = Query(default=None),
    jurisdiction: str | None = Query(default=None),
    policy_level: str | None = Query(default=None),
    domain: str | None = Query(default=None),
    legal_status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedPolicyDocumentsResponse:
    repo = PolicyRepository(db)
    rows, total = repo.list_documents(
        country=country,
        jurisdiction=jurisdiction,
        policy_level=policy_level,
        domain=domain,
        legal_status=legal_status,
        page=page,
        page_size=page_size,
    )
    items = [
        repo.to_schema(
            r,
            include_children=False,
            resolved_status_note=resolve_policy_status(r).note,
        )
        for r in rows
    ]
    return PaginatedPolicyDocumentsResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/documents/{policy_id}", response_model=PolicyDocumentSchema, summary="Get policy document details")
def get_policy_document(policy_id: str, db: Session = Depends(get_db)):
    repo = PolicyRepository(db)
    doc = repo.get_document(policy_id)
    if doc is None:
        return _err(404, "POLICY_NOT_FOUND", f"Policy document '{policy_id}' not found.")
    return repo.to_schema(doc, include_children=True, resolved_status_note=resolve_policy_status(doc).note)
