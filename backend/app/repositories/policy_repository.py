"""SQLAlchemy repository for National & Regional Policy Documents, Provisions, and Indicators."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    PolicyDocumentRecord,
    PolicyIndicatorRecord,
    PolicyProvisionRecord,
    PolicyRelationshipRecord,
)
from app.schemas.nlp.alignment import (
    PolicyDocumentSchema,
    PolicyIndicatorSchema,
    PolicyProvisionSchema,
)


class PolicyRepository:
    """Persists and queries policy documents, extracted provisions, indicators, and inter-policy links."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_document(self, policy_id: str) -> PolicyDocumentRecord | None:
        return self.db.execute(
            select(PolicyDocumentRecord).where(PolicyDocumentRecord.policy_id == policy_id)
        ).scalar_one_or_none()

    def list_documents(
        self,
        *,
        country: str | None = None,
        jurisdiction: str | None = None,
        policy_level: str | None = None,
        domain: str | None = None,
        legal_status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[PolicyDocumentRecord], int]:
        stmt = select(PolicyDocumentRecord)
        cnt_stmt = select(func.count(PolicyDocumentRecord.id))

        filters = []
        if country:
            filters.append(PolicyDocumentRecord.country.ilike(country))
        if jurisdiction:
            filters.append(PolicyDocumentRecord.jurisdiction.ilike(f"%{jurisdiction}%"))
        if policy_level:
            filters.append(PolicyDocumentRecord.policy_level == policy_level)
        if domain:
            filters.append(PolicyDocumentRecord.domain == domain)
        if legal_status:
            filters.append(PolicyDocumentRecord.legal_status == legal_status)

        for flt in filters:
            stmt = stmt.where(flt)
            cnt_stmt = cnt_stmt.where(flt)

        total = self.db.execute(cnt_stmt).scalar_one()
        rows = self.db.execute(
            stmt.order_by(PolicyDocumentRecord.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
        return list(rows), total

    def get_provisions(self, policy_id: str) -> list[PolicyProvisionSchema]:
        rows = self.db.execute(
            select(PolicyProvisionRecord)
            .where(PolicyProvisionRecord.policy_id == policy_id)
            .order_by(PolicyProvisionRecord.id.asc())
        ).scalars().all()
        return [
            PolicyProvisionSchema(
                provision_id=r.provision_id,
                policy_id=r.policy_id,
                element_type=r.element_type,
                section_heading=r.section_heading,
                page_number=r.page_number,
                table_ref=r.table_ref,
                row_index=r.row_index,
                original_text=r.original_text,
                normalized_text=r.normalized_text,
                target_populations=list(r.target_populations_json),
                geographic_scope=r.geographic_scope,
                temporal_scope=r.temporal_scope,
                responsible_institution=r.responsible_institution,
                extraction_method=r.extraction_method,
                algorithm_version=r.algorithm_version,
                validation_status=r.validation_status,
            )
            for r in rows
        ]

    def get_indicators(self, policy_id: str) -> list[PolicyIndicatorSchema]:
        rows = self.db.execute(
            select(PolicyIndicatorRecord)
            .where(PolicyIndicatorRecord.policy_id == policy_id)
            .order_by(PolicyIndicatorRecord.id.asc())
        ).scalars().all()
        return [
            PolicyIndicatorSchema(
                policy_indicator_id=r.policy_indicator_id,
                policy_id=r.policy_id,
                provision_id=r.provision_id,
                name=r.name,
                target_value=r.target_value,
                unit=r.unit,
                page_number=r.page_number,
                validation_status=r.validation_status,
            )
            for r in rows
        ]

    def to_schema(
        self,
        doc: PolicyDocumentRecord,
        *,
        include_children: bool = True,
        resolved_status_note: str | None = None,
    ) -> PolicyDocumentSchema:
        provs = self.get_provisions(doc.policy_id) if include_children else []
        inds = self.get_indicators(doc.policy_id) if include_children else []
        return PolicyDocumentSchema(
            policy_id=doc.policy_id,
            title=doc.title,
            document_type=doc.document_type,
            issuing_authority=doc.issuing_authority,
            jurisdiction=doc.jurisdiction,
            country=doc.country,
            policy_level=doc.policy_level,
            legal_status=doc.legal_status,
            resolved_status_note=resolved_status_note,
            domain=doc.domain,
            publication_date=doc.publication_date,
            effective_date=doc.effective_date,
            expiry_date=doc.expiry_date,
            source_url=doc.source_url,
            source_document_id=doc.source_document_id,
            supersedes_document_id=doc.supersedes_document_id,
            amended_by_document_id=doc.amended_by_document_id,
            version=doc.version,
            source_type=doc.source_type,
            verification_status=doc.verification_status,
            extraction_status=doc.extraction_status,
            provisions=provs,
            indicators=inds,
            created_at=doc.created_at,
        )

    def add_relationship(
        self,
        *,
        relationship_id: str,
        source_policy_id: str,
        target_policy_id: str,
        relationship_type: str,
        notes: str | None = None,
    ) -> PolicyRelationshipRecord:
        rec = PolicyRelationshipRecord(
            relationship_id=relationship_id,
            source_policy_id=source_policy_id,
            target_policy_id=target_policy_id,
            relationship_type=relationship_type,
            notes=notes,
        )
        self.db.add(rec)
        self.db.commit()
        return rec
