"""Tests for rule-based Factor Role Classification (Sprint 5A)."""

from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.services.root_cause.factor_classifier import classify_factor_role
from app.services.root_cause.graph_retriever import UpstreamCandidateData


def _make_rel(rel_type: str, causal_status: str) -> GraphRelationshipSchema:
    return GraphRelationshipSchema(
        relationship_id=f"R-{rel_type}",
        source_node_id="SRC",
        target_node_id="TGT",
        relationship_type=rel_type,  # type: ignore[arg-type]
        document_id="DOC-1",
        evidence_id="EVD-1",
        causal_status=causal_status,  # type: ignore[arg-type]
        validation_status="approved",
    )


def test_classify_validated_causal_factor():
    cand = UpstreamCandidateData(
        node=GraphNodeSchema(id="N1", canonical_name="Degradasi lahan", node_type="Cause", verification_status="verified"),
        min_hop=1,
        relationships=[_make_rel("CAUSES", "expert_validated")],
    )
    res = classify_factor_role(cand)
    assert res.factor_role == "validated_causal_factor"
    assert res.classification_method == "rule_based"


def test_classify_symptom_from_impact_or_price_indicator():
    cand = UpstreamCandidateData(
        node=GraphNodeSchema(id="N2", canonical_name="Kenaikan harga pangan", node_type="Impact"),
        min_hop=1,
        relationships=[_make_rel("AFFECTS", "association")],
    )
    res = classify_factor_role(cand)
    assert res.factor_role == "symptom"


def test_classify_structural_driver_candidate():
    cand = UpstreamCandidateData(
        node=GraphNodeSchema(id="N3", canonical_name="Keterbatasan infrastruktur logistik", node_type="Cause"),
        min_hop=2,
        relationships=[_make_rel("MAY_CONTRIBUTE_TO", "mechanism_hypothesis")],
    )
    res = classify_factor_role(cand)
    assert res.factor_role == "structural_driver_candidate"


def test_classify_intermediate_factor():
    cand = UpstreamCandidateData(
        node=GraphNodeSchema(id="N4", canonical_name="Gangguan distribusi pangan", node_type="Cause"),
        min_hop=1,
        relationships=[_make_rel("MAY_CONTRIBUTE_TO", "reported_causal_claim")],
    )
    res = classify_factor_role(cand)
    assert res.factor_role == "intermediate_factor"


def test_classify_pure_association_as_unknown():
    cand = UpstreamCandidateData(
        node=GraphNodeSchema(id="N5", canonical_name="Fluktuasi cuaca musiman", node_type="Cause"),
        min_hop=1,
        relationships=[_make_rel("ASSOCIATED_WITH", "association")],
    )
    res = classify_factor_role(cand)
    assert res.factor_role == "unknown"
