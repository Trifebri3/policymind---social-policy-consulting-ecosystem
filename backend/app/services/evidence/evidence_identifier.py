"""Evidence quotation identification and 6-dimension qualitative metadata builder."""

from dataclasses import dataclass
import hashlib
from typing import Any
import uuid

from app.db.models import EvidenceRecord
from app.schemas.nlp.evidence_link import EvidenceQualityDimension, EvidenceQualityMetadata


@dataclass(frozen=True)
class IdentifiedEvidence:
    """In-memory identified evidence span before DB persistence."""

    evidence_id: str
    document_id: str
    chunk_id: str
    quote_text: str
    quote_hash: str
    start_offset: int
    end_offset: int
    page_number: int | None
    section: str | None
    source_type: str
    metadata: dict[str, Any]
    quality_metadata: EvidenceQualityMetadata


def build_quality_metadata(
    document_metadata: dict[str, Any],
    source_type: str,
    has_geographic_scope: bool = False,
) -> EvidenceQualityMetadata:
    """Build 6 independent qualitative evidence dimensions (no composite score)."""
    has_author_or_org = bool(document_metadata.get("author") or document_metadata.get("organization") or document_metadata.get("creator"))
    pub_date = document_metadata.get("publication_date") or document_metadata.get("creation_date") or document_metadata.get("created")
    methodology = document_metadata.get("methodology")

    if source_type == "synthetic":
        prov_dim = EvidenceQualityDimension(
            level="low",
            reason="Synthetic test record; not a real-world citation.",
        )
    elif has_author_or_org:
        prov_dim = EvidenceQualityDimension(
            level="medium",
            reason="Source document includes author/organization metadata; pending human verification.",
        )
    else:
        prov_dim = EvidenceQualityDimension(
            level="low",
            reason="Uploaded document lacks author/organization attribution metadata.",
        )

    recency_dim = (
        EvidenceQualityDimension(level="medium", reason=f"Publication/creation date recorded: {pub_date}.")
        if pub_date
        else EvidenceQualityDimension(level="unknown", reason="Publication date not available in metadata.")
    )

    method_dim = (
        EvidenceQualityDimension(level="medium", reason=f"Methodology noted: {methodology}.")
        if methodology
        else EvidenceQualityDimension(level="unknown", reason="No explicit methodology metadata extracted.")
    )

    geo_dim = (
        EvidenceQualityDimension(level="medium", reason="Geographic scope identified in source span.")
        if has_geographic_scope
        else EvidenceQualityDimension(level="unknown", reason="Geographic fit not established.")
    )

    return EvidenceQualityMetadata(
        source_provenance=prov_dim,
        recency=recency_dim,
        methodological_transparency=method_dim,
        geographic_fit=geo_dim,
        independence=EvidenceQualityDimension(
            level="unknown",
            reason="Cross-source independence requires multi-document comparison.",
        ),
        relevance=EvidenceQualityDimension(
            level="medium",
            reason="Quotation originates from the same source segment as the candidate claim.",
        ),
    )


def identify_evidence_span(
    document_id: str,
    chunk_id: str,
    quote_text: str,
    start_offset: int,
    end_offset: int,
    page_number: int | None = None,
    section: str | None = None,
    source_type: str = "uploaded_document",
    document_metadata: dict[str, Any] | None = None,
    has_geographic_scope: bool = False,
) -> IdentifiedEvidence:
    """Create an IdentifiedEvidence object with deterministic quote_hash and quality metadata."""
    meta = document_metadata or {}
    quote_hash = hashlib.sha256(f"{document_id}|{chunk_id}|{start_offset}|{end_offset}|{quote_text}".encode("utf-8")).hexdigest()
    quality = build_quality_metadata(meta, source_type=source_type, has_geographic_scope=has_geographic_scope)

    return IdentifiedEvidence(
        evidence_id=f"EVD-{uuid.uuid4().hex[:12].upper()}",
        document_id=document_id,
        chunk_id=chunk_id,
        quote_text=quote_text,
        quote_hash=quote_hash,
        start_offset=start_offset,
        end_offset=end_offset,
        page_number=page_number,
        section=section,
        source_type=source_type,
        metadata=meta,
        quality_metadata=quality,
    )


def to_evidence_record(ev: IdentifiedEvidence) -> EvidenceRecord:
    """Convert IdentifiedEvidence to SQLAlchemy EvidenceRecord."""
    meta = ev.metadata
    return EvidenceRecord(
        evidence_id=ev.evidence_id,
        document_id=ev.document_id,
        chunk_id=ev.chunk_id,
        quote_hash=ev.quote_hash,
        quote_text=ev.quote_text,
        page_number=ev.page_number,
        section=ev.section,
        author=meta.get("author") or meta.get("creator"),
        organization=meta.get("organization") or meta.get("producer"),
        publication_date=meta.get("publication_date") or meta.get("creation_date") or meta.get("created"),
        source_url=meta.get("source_url"),
        doi=meta.get("doi"),
        methodology=meta.get("methodology"),
        source_type=ev.source_type,
        provenance_json={
            "document_id": ev.document_id,
            "chunk_id": ev.chunk_id,
            "page_number": ev.page_number,
            "section": ev.section,
            "start_offset": ev.start_offset,
            "end_offset": ev.end_offset,
        },
        quality_metadata_json=ev.quality_metadata.model_dump(mode="json"),
    )
