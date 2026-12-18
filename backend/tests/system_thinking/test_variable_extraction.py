"""Tests for variable extraction and entity-vs-variable distinction (Sprint 5B)."""

from app.schemas.nlp.graph import GraphNodeSchema
from app.services.system_thinking.variable_extractor import (
    extract_variables_from_graph_nodes,
    extract_variables_from_texts,
)


def test_distinguishes_variables_from_actors_and_locations():
    nodes = [
        GraphNodeSchema(id="N1", canonical_name="Pendapatan petani", node_type="Impact"),
        GraphNodeSchema(id="N2", canonical_name="Kelompok tani", node_type="Entity"),
        GraphNodeSchema(id="N3", canonical_name="Kabupaten Bandung", node_type="Location"),
        GraphNodeSchema(id="N4", canonical_name="Kapasitas kelembagaan kelompok tani", node_type="Entity"),
    ]
    vars_out = extract_variables_from_graph_nodes(analysis_id="ST-1", nodes=nodes)
    names = {v.display_name for v in vars_out}
    assert "Pendapatan petani" in names
    assert "Kapasitas kelembagaan kelompok tani" in names
    assert "Kelompok tani" not in names
    assert "Kabupaten Bandung" not in names
    assert all(v.unit is None for v in vars_out)  # Never fabricate units


def test_extracts_indonesian_and_english_variables_from_text():
    texts = [
        "Peningkatan produktivitas pertanian mendorong pendapatan petani.",
        "Higher agricultural productivity raises farmer income and reduces production cost.",
    ]
    vars_out = extract_variables_from_texts(
        analysis_id="ST-1",
        texts=texts,
        claim_ids_by_idx={0: "CLM-1", 1: "CLM-2"},
    )
    canonical = {v.canonical_name for v in vars_out}
    assert "produktivitas pertanian" in canonical
    assert "agricultural productivity" in canonical
    assert "farmer income" in canonical
    assert "production cost" in canonical
    assert any(v.source_claim_ids == ["CLM-1"] for v in vars_out)
