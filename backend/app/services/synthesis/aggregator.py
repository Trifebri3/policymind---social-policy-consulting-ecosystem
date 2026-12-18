"""Evidence Aggregation Engine collecting traceable, deduplicated evidence across agents."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import EvidenceRecord
from app.repositories.root_cause_repository import RootCauseRepository
from app.schemas.nlp.orchestration import OrchestrationState
from app.schemas.nlp.synthesis import EvidenceBundleItem


def aggregate_evidence(db: Session, state: OrchestrationState) -> list[EvidenceBundleItem]:
    """Collect and deduplicate evidence across workflow outputs without upgrading validation status."""
    items: list[EvidenceBundleItem] = []
    seen_ids: set[str] = set()

    if state.root_cause_analysis_id:
        rca_repo = RootCauseRepository(db)
        cands = rca_repo.list_candidates(state.root_cause_analysis_id, page=1, page_size=100).items
        for cand in cands:
            for ev in cand.evidence_links:
                if ev.evidence_id in seen_ids:
                    continue
                seen_ids.add(ev.evidence_id)
                is_syn = ev.source_type == "synthetic"
                items.append(
                    EvidenceBundleItem(
                        evidence_id=ev.evidence_id,
                        document_id=ev.document_id,
                        claim_id=ev.claim_id,
                        quote_text=ev.quote_text,
                        stance=ev.stance,
                        source_type=ev.source_type,
                        validation_status=ev.validation_status,
                        is_synthetic=is_syn,
                        limitations=["Synthetic test evidence; cannot be cited as empirical proof."] if is_syn else [],
                    )
                )

    # Also resolve any EvidenceRecords linked to orchestrated document_ids
    if state.document_ids:
        ev_rows = db.execute(
            select(EvidenceRecord).where(EvidenceRecord.document_id.in_(state.document_ids))
        ).scalars().all()
        for r in ev_rows:
            if r.evidence_id in seen_ids:
                continue
            seen_ids.add(r.evidence_id)
            is_syn = r.source_type == "synthetic"
            items.append(
                EvidenceBundleItem(
                    evidence_id=r.evidence_id,
                    document_id=r.document_id,
                    quote_text=r.quote_text,
                    page_number=r.page_number,
                    section=r.section,
                    source_type=r.source_type,
                    validation_status="unvalidated",
                    is_synthetic=is_syn,
                    limitations=["Synthetic test evidence; cannot be cited as empirical proof."] if is_syn else [],
                )
            )

    return items
