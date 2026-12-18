"""Tests for canonical Issue resolution and ambiguity handling (Sprint 5A)."""

import pytest

from app.services.root_cause.issue_resolver import RootCauseError, resolve_target_issue
from tests.root_cause.conftest import build_rca_graph


def test_resolve_by_exact_id():
    repo = build_rca_graph()
    outcome = resolve_target_issue(repo, issue_id="ISS-FOD-RUR")
    assert outcome.resolved_node is not None
    assert outcome.resolved_node.id == "ISS-FOD-RUR"
    assert outcome.matching_method == "exact_id"


def test_resolve_by_exact_canonical_name():
    repo = build_rca_graph()
    outcome = resolve_target_issue(repo, issue_query="Ketahanan Pangan Pedesaan")
    assert outcome.resolved_node is not None
    assert outcome.resolved_node.id == "ISS-FOD-RUR"
    assert outcome.matching_method == "exact_name"


def test_resolve_ambiguous_query_requires_selection():
    repo = build_rca_graph()
    outcome = resolve_target_issue(repo, issue_query="Ketahanan Pangan")
    assert outcome.resolved_node is None
    assert outcome.matching_method == "ambiguous_selection_required"
    assert len(outcome.ambiguous_candidates) == 2
    ids = {c.issue_id for c in outcome.ambiguous_candidates}
    assert ids == {"ISS-FOD-RUR", "ISS-FOD-URB"}


def test_resolve_missing_issue_raises_404():
    repo = build_rca_graph()
    with pytest.raises(RootCauseError) as exc:
        resolve_target_issue(repo, issue_id="ISS-DOES-NOT-EXIST")
    assert exc.value.status_code == 404
    assert exc.value.error_code == "ISSUE_NOT_FOUND"


def test_resolve_no_matching_query_raises_404():
    repo = build_rca_graph()
    with pytest.raises(RootCauseError) as exc:
        resolve_target_issue(repo, issue_query="Topik Tidak Pernah Ada XYZ")
    assert exc.value.status_code == 404
