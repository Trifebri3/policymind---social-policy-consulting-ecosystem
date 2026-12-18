"""Policy document registration and metadata validation."""

import uuid

from sqlalchemy.orm import Session

from app.db.models import PolicyDocumentRecord
from app.repositories.policy_repository import PolicyRepository
from app.schemas.nlp.alignment import PolicyDocumentCreateRequest, PolicyDocumentSchema


def register_policy_document(db: Session, req: PolicyDocumentCreateRequest) -> PolicyDocumentSchema:
    """Register a national, ministerial, regional, or institutional policy document."""
    policy_id = f"POL-{uuid.uuid4().hex[:10].upper()}"
    rec = PolicyDocumentRecord(
        policy_id=policy_id,
        title=req.title.strip(),
        document_type=req.document_type.strip(),
        issuing_authority=req.issuing_authority.strip(),
        jurisdiction=req.jurisdiction.strip(),
        country=req.country.strip(),
        policy_level=req.policy_level,
        legal_status=req.legal_status,
        domain=req.domain,
        publication_date=req.publication_date,
        effective_date=req.effective_date,
        expiry_date=req.expiry_date,
        source_url=req.source_url,
        source_document_id=req.source_document_id,
        supersedes_document_id=req.supersedes_document_id,
        amended_by_document_id=req.amended_by_document_id,
        raw_text=req.raw_text,
        version=1,
        source_type=req.source_type,
        verification_status=req.verification_status,
        extraction_status="pending",
        created_by=req.created_by,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    repo = PolicyRepository(db)
    if req.supersedes_document_id and repo.get_document(req.supersedes_document_id):
        repo.add_relationship(
            relationship_id=f"PREL-{uuid.uuid4().hex[:10].upper()}",
            source_policy_id=policy_id,
            target_policy_id=req.supersedes_document_id,
            relationship_type="supersedes",
            notes=f"{req.title} supersedes {req.supersedes_document_id}.",
        )
    return repo.to_schema(rec, include_children=False)
