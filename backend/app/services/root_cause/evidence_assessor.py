"""Multi-dimensional evidence assessor for root-cause candidate factors."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ClaimEvidenceLinkRecord, EvidenceRecord
from app.schemas.nlp.root_cause import (
    AssessmentLevel,
    CandidateEvidenceItem,
    DimensionAssessmentSchema,
    RootCauseAnalyzeRequest,
)
from app.services.root_cause.graph_retriever import UpstreamCandidateData


def _collect_evidence_for_candidate(
    db: Session,
    candidate: UpstreamCandidateData,
) -> list[CandidateEvidenceItem]:
    """Retrieve traceable evidence items from DB linked to candidate relationships or factor name."""
    items: list[CandidateEvidenceItem] = []
    seen_ev_ids: set[str] = set()

    ev_ids = [r.evidence_id for r in candidate.relationships if r.evidence_id]
    if ev_ids:
        ev_rows = db.execute(
            select(EvidenceRecord).where(EvidenceRecord.evidence_id.in_(ev_ids))
        ).scalars().all()
        links_by_ev = {
            lnk.evidence_id: lnk
            for lnk in db.execute(
                select(ClaimEvidenceLinkRecord).where(ClaimEvidenceLinkRecord.evidence_id.in_(ev_ids))
            ).scalars().all()
        }
        for ev in ev_rows:
            lnk = links_by_ev.get(ev.evidence_id)
            stance = lnk.relationship_type if (lnk and lnk.relationship_type in {"supports", "contradicts", "contextualizes"}) else "supports"
            seen_ev_ids.add(ev.evidence_id)
            items.append(
                CandidateEvidenceItem(
                    link_id=lnk.link_id if lnk else f"CEL-{uuid.uuid4().hex[:8].upper()}",
                    evidence_id=ev.evidence_id,
                    claim_id=lnk.claim_id if lnk else None,
                    document_id=ev.document_id,
                    stance=stance,  # type: ignore[arg-type]
                    quote_text=ev.quote_text,
                    source_type=ev.source_type,
                    validation_status=lnk.validation_status if lnk else "unvalidated",
                )
            )

        # Include relationship-level evidence references even if EvidenceRecord is in an external store
        for rel in candidate.relationships:
            if rel.evidence_id and rel.evidence_id not in seen_ev_ids:
                seen_ev_ids.add(rel.evidence_id)
                items.append(
                    CandidateEvidenceItem(
                        link_id=f"CEL-{uuid.uuid4().hex[:8].upper()}",
                        evidence_id=rel.evidence_id,
                        claim_id=rel.claim_id,
                        document_id=rel.document_id,
                        stance="supports",
                        quote_text=rel.source_quote or f"Graph relationship {rel.relationship_type} from {rel.document_id}.",
                        source_type=candidate.node.source_type,
                        validation_status=rel.validation_status,
                    )
                )

    return items


def assess_candidate_evidence(
    db: Session,
    candidate: UpstreamCandidateData,
    request: RootCauseAnalyzeRequest,
) -> tuple[dict[str, DimensionAssessmentSchema], list[CandidateEvidenceItem]]:
    """Assess a candidate factor across 7 independent evidence dimensions."""
    ev_items = _collect_evidence_for_candidate(db, candidate)
    sup_ids = [e.evidence_id for e in ev_items if e.stance == "supports"]
    con_ids = [e.evidence_id for e in ev_items if e.stance == "contradicts"]
    non_synthetic = [e for e in ev_items if e.source_type != "synthetic"]
    distinct_docs = {e.document_id for e in non_synthetic if e.document_id}

    # 1. Relevance
    rel_level: AssessmentLevel = "high" if candidate.min_hop == 1 else ("medium" if candidate.min_hop == 2 else "limited")
    rel_score = 0.85 if candidate.min_hop == 1 else (0.65 if candidate.min_hop == 2 else 0.45)

    # 2. Causal support
    causal_statuses = {r.causal_status for r in candidate.relationships}
    if "expert_validated" in causal_statuses:
        cs_level: AssessmentLevel = "high"
        cs_score = 0.9
        cs_rat = "Expert-validated causal relationship."
    elif "reported_causal_claim" in causal_statuses and sup_ids:
        cs_level = "medium"
        cs_score = 0.6
        cs_rat = "Reported causal claim with supporting evidence; not yet experimentally or expert-validated."
    elif "mechanism_hypothesis" in causal_statuses:
        cs_level = "limited"
        cs_score = 0.4
        cs_rat = "Mechanism hypothesis only; requires empirical validation."
    else:
        cs_level = "low"
        cs_score = 0.2
        cs_rat = "Association or unsubstantiated link without causal mechanism evidence."

    # 3. Source quality
    if not ev_items:
        sq_level: AssessmentLevel = "none"
        sq_score = 0.0
        sq_rat = "No evidence quotations retrieved."
    elif not non_synthetic:
        sq_level = "low"
        sq_score = 0.1
        sq_rat = "Only synthetic placeholder evidence present; cannot be treated as real-world evidence."
    elif any(e.validation_status in {"approved", "verified", "reviewed"} for e in non_synthetic):
        sq_level = "high"
        sq_score = 0.8
        sq_rat = "Traceable non-synthetic evidence with reviewed/approved status."
    else:
        sq_level = "medium"
        sq_score = 0.5
        sq_rat = "Traceable non-synthetic evidence, pending human review."

    # 4. Context fit (geographic)
    geo_scopes = {r.geographic_scope for r in candidate.relationships if r.geographic_scope}
    if not request.geographic_scope:
        cf_level: AssessmentLevel = "unknown"
        cf_score = 0.5
        cf_rat = "No geographic_scope filter specified in request."
    elif any(request.geographic_scope.lower() in g.lower() for g in geo_scopes):
        cf_level = "high"
        cf_score = 0.9
        cf_rat = f"Evidence matches requested geographic_scope '{request.geographic_scope}'."
    else:
        cf_level = "limited"
        cf_score = 0.25
        cf_rat = f"Geographic scope mismatch or missing local data for '{request.geographic_scope}'."

    # 5. Temporal fit
    t_scopes = {r.temporal_scope for r in candidate.relationships if r.temporal_scope}
    if not request.time_period:
        tf_level: AssessmentLevel = "unknown"
        tf_score = 0.5
        tf_rat = "No time_period filter specified in request."
    elif t_scopes:
        tf_level = "medium"
        tf_score = 0.7
        tf_rat = f"Relationship temporal scope recorded: {', '.join(sorted(t_scopes))}."
    else:
        tf_level = "unknown"
        tf_score = 0.3
        tf_rat = "Relationships lack temporal_scope metadata."

    # 6. Independent corroboration
    if len(distinct_docs) >= 2:
        cor_level: AssessmentLevel = "high"
        cor_score = 0.85
        cor_rat = f"Supported across {len(distinct_docs)} distinct non-synthetic documents."
    elif len(distinct_docs) == 1:
        cor_level = "limited"
        cor_score = 0.4
        cor_rat = "Supported by only 1 document; lacks independent corroboration."
    else:
        cor_level = "none"
        cor_score = 0.0
        cor_rat = "No non-synthetic corroborating documents."

    # 7. Contradiction level
    if con_ids:
        con_level: AssessmentLevel = "high" if len(con_ids) >= len(sup_ids) else "medium"
        con_score = 0.2 if con_level == "high" else 0.5
        con_rat = f"Detected {len(con_ids)} contradicting evidence link(s)."
    else:
        con_level = "none"
        con_score = 1.0
        con_rat = "No contradicting evidence detected in retrieved scope."

    assessments = {
        "relevance": DimensionAssessmentSchema(
            dimension="relevance", value=rel_level, numeric_score=rel_score,
            rationale=f"Connected at minimum {candidate.min_hop} hop(s) from target issue.",
            supporting_evidence_ids=sup_ids, contradicting_evidence_ids=con_ids,
        ),
        "causal_support": DimensionAssessmentSchema(
            dimension="causal_support", value=cs_level, numeric_score=cs_score,
            rationale=cs_rat, supporting_evidence_ids=sup_ids, contradicting_evidence_ids=con_ids,
        ),
        "source_quality": DimensionAssessmentSchema(
            dimension="source_quality", value=sq_level, numeric_score=sq_score,
            rationale=sq_rat, supporting_evidence_ids=sup_ids, contradicting_evidence_ids=con_ids,
        ),
        "context_fit": DimensionAssessmentSchema(
            dimension="context_fit", value=cf_level, numeric_score=cf_score,
            rationale=cf_rat, supporting_evidence_ids=sup_ids,
        ),
        "temporal_fit": DimensionAssessmentSchema(
            dimension="temporal_fit", value=tf_level, numeric_score=tf_score,
            rationale=tf_rat, supporting_evidence_ids=sup_ids,
        ),
        "independent_corroboration": DimensionAssessmentSchema(
            dimension="independent_corroboration", value=cor_level, numeric_score=cor_score,
            rationale=cor_rat, supporting_evidence_ids=sup_ids,
        ),
        "contradiction_level": DimensionAssessmentSchema(
            dimension="contradiction_level", value=con_level, numeric_score=con_score,
            rationale=con_rat, contradicting_evidence_ids=con_ids,
        ),
    }
    return assessments, ev_items
