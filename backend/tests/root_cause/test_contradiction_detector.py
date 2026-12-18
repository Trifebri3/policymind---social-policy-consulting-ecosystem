"""Tests for contradiction detection and alternative explanations (Sprint 5A)."""

from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.schemas.nlp.root_cause import (
    CandidateEvidenceItem,
    RootCauseAnalyzeRequest,
    RootCauseCandidateSchema,
)
from app.services.root_cause.alternative_analyzer import build_alternative_explanations
from app.services.root_cause.contradiction_detector import detect_contradictions
from app.services.root_cause.graph_retriever import UpstreamCandidateData


def _cand(cid: str, eid: str, name: str, role: str, items: list[CandidateEvidenceItem]) -> RootCauseCandidateSchema:
    return RootCauseCandidateSchema(
        candidate_id=cid,
        analysis_id="RCA-TEST",
        entity_id=eid,
        factor_name=name,
        factor_role=role,  # type: ignore[arg-type]
        classification_method="rule_based",
        classification_rationale="Test rationale",
        rank_order=1,
        composite_rank_score=0.5,
        ranking_profile="balanced",
        evidence_links=items,
    )


def test_detect_opposing_evidence_and_geo_mismatch():
    items = [
        CandidateEvidenceItem(
            link_id="L1",
            evidence_id="E1",
            document_id="DOC-1",
            stance="supports",
            quote_text="Faktor A menyebabkan masalah.",
            source_type="uploaded_document",
            validation_status="approved",
        ),
        CandidateEvidenceItem(
            link_id="L2",
            evidence_id="E2",
            document_id="DOC-2",
            stance="contradicts",
            quote_text="Faktor A tidak berpengaruh signifikan.",
            source_type="uploaded_document",
            validation_status="approved",
        ),
    ]
    c1 = _cand("C1", "ENT-1", "Faktor A", "intermediate_factor", items)
    raw_map = {
        "ENT-1": UpstreamCandidateData(
            node=GraphNodeSchema(id="ENT-1", canonical_name="Faktor A", node_type="Cause"),
            min_hop=1,
            relationships=[
                GraphRelationshipSchema(
                    relationship_id="R1",
                    source_node_id="ENT-1",
                    target_node_id="ISS-1",
                    relationship_type="MAY_CONTRIBUTE_TO",
                    document_id="DOC-1",
                    geographic_scope="Jawa Timur",
                    validation_status="approved",
                )
            ],
        )
    }
    req = RootCauseAnalyzeRequest(issue_id="ISS-1", geographic_scope="Kabupaten Tasikmalaya")
    findings = detect_contradictions([c1], raw_map, req)
    types = {f.contradiction_type for f in findings}
    assert "opposing_evidence" in types
    assert "geographic_scope_mismatch" in types


def test_alternative_explanations_created_when_multiple_candidates_exist():
    c1 = _cand("C1", "ENT-1", "Faktor Logistik", "structural_driver_candidate", [])
    c2 = _cand("C2", "ENT-2", "Faktor Iklim", "intermediate_factor", [])
    alts = build_alternative_explanations([c1, c2], [])
    assert len(alts) >= 2
    assert any("C1" in a.candidate_ids for a in alts)
    assert any("C2" in a.candidate_ids for a in alts)
