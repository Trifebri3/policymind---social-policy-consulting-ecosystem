"""Tests for multi-dimensional Evidence Assessment and synthetic guard (Sprint 5A)."""

from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.schemas.nlp.root_cause import RootCauseAnalyzeRequest
from app.services.root_cause.evidence_assessor import assess_candidate_evidence
from app.services.root_cause.graph_retriever import UpstreamCandidateData


def test_missing_evidence_reports_none_and_unknown(rca_client):
    app = rca_client.app
    with app.state.db.session_factory() as db:
        cand = UpstreamCandidateData(
            node=GraphNodeSchema(id="CAU-ASSOC", canonical_name="Fluktuasi cuaca", node_type="Cause"),
            min_hop=1,
            relationships=[
                GraphRelationshipSchema(
                    relationship_id="R-NO-EVD",
                    source_node_id="CAU-ASSOC",
                    target_node_id="ISS-FOD-RUR",
                    relationship_type="ASSOCIATED_WITH",
                    document_id="DOC-X",
                    evidence_id=None,
                    causal_status="association",
                    validation_status="approved",
                )
            ],
        )
        req = RootCauseAnalyzeRequest(issue_id="ISS-FOD-RUR")
        dims, items = assess_candidate_evidence(db, cand, req)
        assert len(items) == 0
        assert dims["source_quality"].value == "none"
        assert dims["independent_corroboration"].value == "none"
        assert dims["causal_support"].value == "low"


def test_contradicting_evidence_is_captured(rca_client):
    app = rca_client.app
    with app.state.db.session_factory() as db:
        cand = UpstreamCandidateData(
            node=GraphNodeSchema(id="IMP-PRC", canonical_name="Kenaikan harga", node_type="Impact"),
            min_hop=1,
            relationships=[
                GraphRelationshipSchema(
                    relationship_id="R-PRC-FOD",
                    source_node_id="IMP-PRC",
                    target_node_id="ISS-FOD-RUR",
                    relationship_type="AFFECTS",
                    document_id="DOC-RCA-2",
                    evidence_id="EVD-PRC",
                    causal_status="association",
                    validation_status="approved",
                    geographic_scope="Kabupaten Tasikmalaya",
                    temporal_scope="2025",
                )
            ],
        )
        req = RootCauseAnalyzeRequest(
            issue_id="ISS-FOD-RUR",
            geographic_scope="Kabupaten Tasikmalaya",
        )
        dims, items = assess_candidate_evidence(db, cand, req)
        assert any(i.stance == "contradicts" for i in items)
        assert dims["contradiction_level"].value == "high"
        assert "EVD-PRC" in dims["contradiction_level"].contradicting_evidence_ids


def test_synthetic_evidence_guard_marks_source_quality_low(rca_client):
    app = rca_client.app
    with app.state.db.session_factory() as db:
        cand = UpstreamCandidateData(
            node=GraphNodeSchema(
                id="CAU-SYN",
                canonical_name="Faktor sintetis",
                node_type="Cause",
                source_type="synthetic",
            ),
            min_hop=1,
            relationships=[
                GraphRelationshipSchema(
                    relationship_id="R-SYN-FOD",
                    source_node_id="CAU-SYN",
                    target_node_id="ISS-FOD-RUR",
                    relationship_type="MAY_CONTRIBUTE_TO",
                    document_id="DOC-RCA-SYN",
                    evidence_id="EVD-SYN",
                    causal_status="reported_causal_claim",
                    validation_status="approved",
                    source_type="synthetic",
                )
            ],
        )
        req = RootCauseAnalyzeRequest(issue_id="ISS-FOD-RUR")
        dims, _ = assess_candidate_evidence(db, cand, req)
        assert dims["source_quality"].value == "low"
        assert "synthetic" in dims["source_quality"].rationale.lower()
