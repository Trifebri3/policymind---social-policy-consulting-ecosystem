"""Tests for reinforcing, balancing, and unclassified loop classification (Sprint 5B)."""

from app.schemas.nlp.system_thinking import (
    CausalRelationshipSchema,
    DelayAssessmentSchema,
    SystemVariableSchema,
)
from app.services.system_thinking.loop_classifier import classify_feedback_loops
from app.services.system_thinking.loop_detector import DetectedCycle


def _v(vid: str) -> SystemVariableSchema:
    return SystemVariableSchema(variable_id=vid, analysis_id="ST-1", canonical_name=vid.lower(), display_name=vid)


def _r(rid: str, src: str, tgt: str, pol: str, rtype: str = "reported_causal_claim") -> CausalRelationshipSchema:
    return CausalRelationshipSchema(
        relationship_id=rid,
        analysis_id="ST-1",
        source_variable_id=src,
        target_variable_id=tgt,
        polarity=pol,  # type: ignore[arg-type]
        relationship_type=rtype,  # type: ignore[arg-type]
        delay=DelayAssessmentSchema(delay_id=f"D-{rid}", relationship_id=rid),
        evidence_ids=["EVD-1"],
        algorithm_version="st-cld-5b-v1.0",
    )


def test_even_negative_is_reinforcing_odd_is_balancing():
    vs = [_v("A"), _v("B"), _v("C")]
    # 2 negative edges -> even -> reinforcing
    rs_even = [_r("R1", "A", "B", "negative"), _r("R2", "B", "C", "negative"), _r("R3", "C", "A", "positive")]
    cycle = DetectedCycle(variable_ids=["A", "B", "C", "A"], relationship_ids=["R1", "R2", "R3"])
    res_even = classify_feedback_loops(analysis_id="ST-1", cycles=[cycle], variables=vs, relationships=rs_even)
    assert res_even[0].loop_type == "reinforcing"
    assert res_even[0].negative_edge_count == 2

    # 1 negative edge -> odd -> balancing
    rs_odd = [_r("R1", "A", "B", "positive"), _r("R2", "B", "C", "positive"), _r("R3", "C", "A", "negative")]
    res_odd = classify_feedback_loops(analysis_id="ST-1", cycles=[cycle], variables=vs, relationships=rs_odd)
    assert res_odd[0].loop_type == "balancing"
    assert res_odd[0].negative_edge_count == 1


def test_unknown_polarity_or_association_stays_unclassified():
    vs = [_v("A"), _v("B")]
    cycle = DetectedCycle(variable_ids=["A", "B", "A"], relationship_ids=["R1", "R2"])

    rs_unk = [_r("R1", "A", "B", "positive"), _r("R2", "B", "A", "unknown")]
    res_unk = classify_feedback_loops(analysis_id="ST-1", cycles=[cycle], variables=vs, relationships=rs_unk)
    assert res_unk[0].loop_type == "unclassified"
    assert res_unk[0].has_unknown_polarity is True

    rs_assoc = [_r("R1", "A", "B", "positive"), _r("R2", "B", "A", "positive", rtype="association_only")]
    res_assoc = classify_feedback_loops(analysis_id="ST-1", cycles=[cycle], variables=vs, relationships=rs_assoc)
    assert res_assoc[0].loop_type == "unclassified"
    assert res_assoc[0].has_association_only is True
