"""Tests for bounded feedback loop detection (no-cycle, R, B, intersecting, caps, timeout) (Sprint 5B)."""

from app.schemas.nlp.system_thinking import (
    CausalRelationshipSchema,
    DelayAssessmentSchema,
    SystemVariableSchema,
)
from app.services.system_thinking.graph_builder import build_bounded_system_graph
from app.services.system_thinking.loop_detector import detect_feedback_loops


def _v(vid: str) -> SystemVariableSchema:
    return SystemVariableSchema(variable_id=vid, analysis_id="ST-1", canonical_name=vid.lower(), display_name=vid)


def _r(rid: str, src: str, tgt: str, pol: str = "positive") -> CausalRelationshipSchema:
    return CausalRelationshipSchema(
        relationship_id=rid,
        analysis_id="ST-1",
        source_variable_id=src,
        target_variable_id=tgt,
        polarity=pol,  # type: ignore[arg-type]
        relationship_type="causal_hypothesis",
        delay=DelayAssessmentSchema(delay_id=f"D-{rid}", relationship_id=rid),
        algorithm_version="st-cld-5b-v1.0",
    )


def test_no_cycle_graph_returns_empty():
    vs = [_v("A"), _v("B"), _v("C")]
    rs = [_r("R1", "A", "B"), _r("R2", "B", "C")]
    g = build_bounded_system_graph(vs, rs)
    cycles, timed_out = detect_feedback_loops(g)
    assert cycles == []
    assert not timed_out


def test_detects_intersecting_loops_and_enforces_length_and_cap():
    vs = [_v("A"), _v("B"), _v("C"), _v("D")]
    # Cycle 1: A -> B -> A (len 2)
    # Cycle 2: A -> B -> C -> D -> A (len 4)
    rs = [
        _r("R1", "A", "B"),
        _r("R2", "B", "A"),
        _r("R3", "B", "C"),
        _r("R4", "C", "D"),
        _r("R5", "D", "A"),
    ]
    g = build_bounded_system_graph(vs, rs)

    cycles_all, _ = detect_feedback_loops(g, max_loop_length=6, max_loops=10)
    assert len(cycles_all) == 2

    cycles_short, _ = detect_feedback_loops(g, max_loop_length=2, max_loops=10)
    assert len(cycles_short) == 1
    assert len(cycles_short[0].relationship_ids) == 2

    cycles_capped, _ = detect_feedback_loops(g, max_loop_length=6, max_loops=1)
    assert len(cycles_capped) == 1


def test_zero_timeout_triggers_safe_early_stop():
    vs = [_v("A"), _v("B")]
    rs = [_r("R1", "A", "B"), _r("R2", "B", "A")]
    g = build_bounded_system_graph(vs, rs)
    cycles, timed_out = detect_feedback_loops(g, query_timeout_seconds=-1.0)
    assert timed_out is True
    assert cycles == []
