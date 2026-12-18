"""Tests for governance, domain, geographic, temporal, and evidence filtering."""

from app.schemas.nlp.graph_traversal import GraphFilterSpec
from app.services.graph_analytics.graph_projection_service import project_subgraph


def test_graph_filters_decision_support_vs_exploration(graph_repo):
    # Decision-support mode excludes unvalidated and synthetic
    ds_nodes, ds_rels = project_subgraph(graph_repo, GraphFilterSpec(mode="decision_support"))
    ds_ids = {n.id for n in ds_nodes}
    assert "CAU-UNV" not in ds_ids
    assert "ISS-SYN" not in ds_ids

    # Exploration mode includes unvalidated candidates
    ex_nodes, ex_rels = project_subgraph(graph_repo, GraphFilterSpec(mode="exploration"))
    ex_ids = {n.id for n in ex_nodes}
    assert "CAU-UNV" in ex_ids
    assert "ISS-SYN" not in ex_ids  # synthetic still excluded unless source_type includes synthetic

    # Evidence and geographic filter
    ev_nodes, ev_rels = project_subgraph(
        graph_repo,
        GraphFilterSpec(mode="decision_support", has_evidence=True, geographic_scope="Bandung"),
    )
    assert all(r.evidence_id is not None for r in ev_rels)
    assert len(ev_rels) == 5
