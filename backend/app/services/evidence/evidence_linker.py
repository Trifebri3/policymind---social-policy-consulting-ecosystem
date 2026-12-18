"""Evidence linker connecting candidate claims to validated source evidence records."""

import uuid

from app.db.models import ClaimEvidenceLinkRecord
from app.repositories.evidence_link_repository import EvidenceLinkRepository
from app.services.evidence.evidence_identifier import IdentifiedEvidence, to_evidence_record
from app.services.evidence.provenance_validator import validate_evidence_offsets
from app.services.evidence.relationship_classifier import classify_evidence_relationship

EVIDENCE_LINKER_VERSION = "2026.01"


class EvidenceLinker:
    """Links claims to identified evidence quotations and persists ClaimEvidenceLinkRecord."""

    def __init__(self, repo: EvidenceLinkRepository) -> None:
        self._repo = repo

    def link(
        self,
        claim_id: str,
        claim_text: str,
        claim_polarity: str,
        evidence: IdentifiedEvidence,
        source_text: str,
    ) -> tuple[ClaimEvidenceLinkRecord | None, bool]:
        if not validate_evidence_offsets(
            source_text=source_text,
            quote_text=evidence.quote_text,
            start_offset=evidence.start_offset,
            end_offset=evidence.end_offset,
        ):
            return None, False

        ev_record = self._repo.get_or_create_evidence(to_evidence_record(evidence))
        rel_type, explanation = classify_evidence_relationship(
            claim_text=claim_text,
            claim_polarity=claim_polarity,
            quote_text=evidence.quote_text,
        )

        link_rec = ClaimEvidenceLinkRecord(
            link_id=f"LNK-{uuid.uuid4().hex[:12].upper()}",
            claim_id=claim_id,
            evidence_id=ev_record.evidence_id,
            document_id=evidence.document_id,
            chunk_id=evidence.chunk_id,
            quote_text=evidence.quote_text,
            relationship_type=rel_type,
            explanation=explanation,
            evidence_start_offset=evidence.start_offset,
            evidence_end_offset=evidence.end_offset,
            extraction_method="rule_based",
            algorithm_version=f"evidence_linker-{EVIDENCE_LINKER_VERSION}",
            validation_status="unvalidated",
            review_status="pending_review",
        )
        return self._repo.create_link_idempotent(link_rec)
