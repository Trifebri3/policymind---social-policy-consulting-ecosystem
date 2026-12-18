"""Deterministic Evidence Grounding & Hallucination Evaluator (Sprint 8C)."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import DocumentRecord, EvidenceRecord
from app.evaluation.schemas import GroundingCheckItem, GroundingStatus


def evaluate_evidence_grounding(
    db: Session,
    statements: list[dict[str, Any]],
) -> tuple[GroundingStatus, list[GroundingCheckItem]]:
    """Deterministically verify citations, quotes, pages, provenance, and contradictions."""
    if not statements:
        return "not_assessed", []

    findings: list[GroundingCheckItem] = []
    for idx, stmt in enumerate(statements, start=1):
        sid = str(stmt.get("statement_id") or f"STMT-{idx:03d}")
        text = str(stmt.get("statement_text") or "")
        doc_id = stmt.get("cited_document_id")
        ev_id = stmt.get("cited_evidence_id")
        cited_quote = stmt.get("cited_quote")
        cited_page = stmt.get("cited_page")
        stance = str(stmt.get("relationship") or "supports")

        if not doc_id and not ev_id:
            findings.append(
                GroundingCheckItem(
                    statement_id=sid,
                    statement_text=text,
                    status="unsupported",
                    reason="No cited_document_id or cited_evidence_id provided.",
                )
            )
            continue

        doc = (
            db.execute(select(DocumentRecord).where(DocumentRecord.document_id == doc_id)).scalar_one_or_none()
            if doc_id
            else None
        )
        ev = (
            db.execute(select(EvidenceRecord).where(EvidenceRecord.evidence_id == ev_id)).scalar_one_or_none()
            if ev_id
            else None
        )

        if doc is None and ev is None:
            findings.append(
                GroundingCheckItem(
                    statement_id=sid,
                    statement_text=text,
                    cited_document_id=doc_id,
                    cited_page=cited_page,
                    cited_quote=cited_quote,
                    status="unsupported",
                    reason="Cited document or evidence record does not exist in Knowledge Base.",
                )
            )
            continue

        is_syn = (doc is not None and doc.source_type == "synthetic") or (
            ev is not None and ev.source_type == "synthetic"
        )
        if stance == "contradicts":
            findings.append(
                GroundingCheckItem(
                    statement_id=sid,
                    statement_text=text,
                    cited_document_id=doc_id,
                    cited_page=cited_page,
                    cited_quote=cited_quote,
                    status="contradicted",
                    reason="Referenced evidence explicitly contradicts the statement.",
                    is_synthetic_source=is_syn,
                )
            )
            continue

        quote_ok = True
        page_ok = True
        if cited_quote:
            haystack = ""
            if doc is not None:
                haystack += f" {doc.original_text} {doc.normalized_text}"
            if ev is not None:
                haystack += f" {ev.quote_text}"
            quote_ok = cited_quote.strip().lower() in haystack.lower()

        if cited_page is not None and ev is not None and ev.page_number is not None:
            page_ok = cited_page == ev.page_number

        if quote_ok and page_ok and not is_syn:
            status: GroundingStatus = "supported"
            reason = "Citation resolved, quote matched, and page/provenance consistent."
        elif quote_ok and is_syn:
            status = "partially_supported"
            reason = "Quote matched but source_type is 'synthetic'; cannot be treated as empirical ground truth."
        elif quote_ok or page_ok:
            status = "partially_supported"
            reason = "Source exists, but exact quote or page number mismatch detected."
        else:
            status = "unsupported"
            reason = "Neither cited quote nor page matched the resolved source record."

        findings.append(
            GroundingCheckItem(
                statement_id=sid,
                statement_text=text,
                cited_document_id=doc_id,
                cited_page=cited_page,
                cited_quote=cited_quote,
                status=status,
                reason=reason,
                is_synthetic_source=is_syn,
            )
        )

    statuses = {f.status for f in findings}
    if "contradicted" in statuses:
        overall: GroundingStatus = "contradicted"
    elif "unsupported" in statuses and len(statuses) == 1:
        overall = "unsupported"
    elif statuses == {"supported"}:
        overall = "supported"
    else:
        overall = "partially_supported"

    return overall, findings
