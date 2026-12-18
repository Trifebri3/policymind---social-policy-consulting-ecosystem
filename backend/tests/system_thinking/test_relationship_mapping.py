"""Tests for causal relationship mapping and epistemic status preservation (Sprint 5B)."""

from app.schemas.nlp.graph import GraphRelationshipSchema
from app.schemas.nlp.system_thinking import SystemVariableSchema
from app.services.system_thinking.relationship_mapper import map_graph_relationships_to_variables


def test_maps_epistemic_types_and_preserves_association_only():
    v1 = SystemVariableSchema(variable_id="V1", analysis_id="ST-1", canonical_name="a", display_name="A", source_node_ids=["N1"])
    v2 = SystemVariableSchema(variable_id="V2", analysis_id="ST-1", canonical_name="b", display_name="B", source_node_ids=["N2"])

    g_rels = [
        GraphRelationshipSchema(
            relationship_id="R1",
            source_node_id="N1",
            target_node_id="N2",
            relationship_type="ASSOCIATED_WITH",
            document_id="DOC-1",
            causal_status="association",
            validation_status="approved",
        ),
        GraphRelationshipSchema(
            relationship_id="R2",
            source_node_id="N2",
            target_node_id="N1",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-2",
            evidence_id="EVD-2",
            source_quote="Peningkatan B menurunkan A.",
            causal_status="reported_causal_claim",
            validation_status="approved",
        ),
    ]
    mapped = map_graph_relationships_to_variables(
        analysis_id="ST-1",
        variables=[v1, v2],
        graph_relationships=g_rels,
    )
    assert len(mapped) == 2
    by_dir = {(r.source_variable_id, r.target_variable_id): r for r in mapped}
    assert by_dir[("V1", "V2")].relationship_type == "association_only"
    assert by_dir[("V1", "V2")].polarity == "unknown"
    assert by_dir[("V2", "V1")].relationship_type == "reported_causal_claim"
    assert by_dir[("V2", "V1")].polarity == "negative"
