"""Tests for bounded upstream Knowledge Graph retrieval (Sprint 5A)."""

from app.schemas.nlp.root_cause import RootCauseAnalyzeRequest
from app.services.root_cause.graph_retriever import retrieve_upstream_candidates
from tests.root_cause.conftest import build_rca_graph


def test_upstream_retrieval_respects_max_hops():
    repo = build_rca_graph()
    target = repo.get_node("ISS-FOD-RUR")
    assert target is not None

    req_1hop = RootCauseAnalyzeRequest(issue_id="ISS-FOD-RUR", max_hops=1, require_approved_evidence=False)
    cands_1 = retrieve_upstream_candidates(repo, target, req_1hop)
    assert "CAU-DST" in cands_1
    assert "CAU-LOG" not in cands_1  # 2 hops away

    req_2hop = RootCauseAnalyzeRequest(issue_id="ISS-FOD-RUR", max_hops=2, require_approved_evidence=False)
    cands_2 = retrieve_upstream_candidates(repo, target, req_2hop)
    assert "CAU-LOG" in cands_2
    assert cands_2["CAU-LOG"].min_hop == 2
    assert len(cands_2["CAU-LOG"].paths) == 1
    assert cands_2["CAU-LOG"].paths[0].node_ids == ["CAU-LOG", "CAU-DST", "ISS-FOD-RUR"]


def test_decision_support_excludes_unvalidated_unless_enabled():
    repo = build_rca_graph()
    target = repo.get_node("ISS-FOD-RUR")
    assert target is not None

    req_strict = RootCauseAnalyzeRequest(
        issue_id="ISS-FOD-RUR",
        max_hops=2,
        include_unreviewed_candidates=False,
        require_approved_evidence=False,
    )
    cands_strict = retrieve_upstream_candidates(repo, target, req_strict)
    assert "CAU-UNV" not in cands_strict

    req_explore = RootCauseAnalyzeRequest(
        issue_id="ISS-FOD-RUR",
        max_hops=2,
        include_unreviewed_candidates=True,
        require_approved_evidence=False,
    )
    cands_explore = retrieve_upstream_candidates(repo, target, req_explore)
    assert "CAU-UNV" in cands_explore


def test_association_toggle_and_evidence_filter():
    repo = build_rca_graph()
    target = repo.get_node("ISS-FOD-RUR")
    assert target is not None

    req_no_assoc = RootCauseAnalyzeRequest(
        issue_id="ISS-FOD-RUR",
        max_hops=2,
        include_associations=False,
        require_approved_evidence=True,
    )
    cands = retrieve_upstream_candidates(repo, target, req_no_assoc)
    assert "CAU-ASSOC" not in cands
    assert "CAU-VAL" in cands
