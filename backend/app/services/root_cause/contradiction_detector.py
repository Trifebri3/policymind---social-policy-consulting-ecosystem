"""Contradiction and scope-mismatch detector for Root Cause candidates."""

import uuid

from app.schemas.nlp.root_cause import ContradictionFinding, RootCauseAnalyzeRequest, RootCauseCandidateSchema
from app.services.root_cause.graph_retriever import UpstreamCandidateData


def detect_contradictions(
    candidates: list[RootCauseCandidateSchema],
    raw_map: dict[str, UpstreamCandidateData],
    request: RootCauseAnalyzeRequest,
) -> list[ContradictionFinding]:
    """Identify contradicting evidence links and geographic/temporal scope mismatches."""
    findings: list[ContradictionFinding] = []

    for cand in candidates:
        supports = [e for e in cand.evidence_links if e.stance == "supports"]
        contradicts = [e for e in cand.evidence_links if e.stance == "contradicts"]

        if supports and contradicts:
            findings.append(
                ContradictionFinding(
                    contradiction_id=f"CTR-{uuid.uuid4().hex[:8].upper()}",
                    candidate_id=cand.candidate_id,
                    contradiction_type="opposing_evidence",
                    description=f"Candidate '{cand.factor_name}' has both supporting and contradicting evidence.",
                    claim_a=supports[0].quote_text,
                    claim_b=contradicts[0].quote_text,
                    source_refs=[supports[0].document_id, contradicts[0].document_id],
                )
            )

        raw = raw_map.get(cand.entity_id)
        if raw and request.geographic_scope:
            geo_scopes = {r.geographic_scope for r in raw.relationships if r.geographic_scope}
            if geo_scopes and not any(request.geographic_scope.lower() in g.lower() for g in geo_scopes):
                findings.append(
                    ContradictionFinding(
                        contradiction_id=f"CTR-{uuid.uuid4().hex[:8].upper()}",
                        candidate_id=cand.candidate_id,
                        contradiction_type="geographic_scope_mismatch",
                        description=(
                            f"Evidence for '{cand.factor_name}' applies to {', '.join(sorted(geo_scopes))}, "
                            f"not requested scope '{request.geographic_scope}'."
                        ),
                        claim_a=f"Requested scope: {request.geographic_scope}",
                        claim_b=f"Observed scope: {', '.join(sorted(geo_scopes))}",
                        source_refs=[r.document_id for r in raw.relationships],
                    )
                )

    return findings
