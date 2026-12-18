"""Bounded directed graph builder for System Thinking feedback loop analysis."""

import networkx as nx

from app.schemas.nlp.system_thinking import CausalRelationshipSchema, SystemVariableSchema


def build_bounded_system_graph(
    variables: list[SystemVariableSchema],
    relationships: list[CausalRelationshipSchema],
    *,
    max_graph_nodes: int = 500,
    include_associations: bool = True,
    include_unreviewed: bool = True,
) -> nx.DiGraph:
    """Build a bounded NetworkX DiGraph validating all node and edge references."""
    graph = nx.DiGraph()

    selected_vars = variables[:max_graph_nodes]
    valid_ids = {v.variable_id for v in selected_vars}

    for v in selected_vars:
        graph.add_node(
            v.variable_id,
            display_name=v.display_name,
            variable_type=v.variable_type,
            validation_status=v.validation_status,
        )

    for rel in relationships:
        if rel.source_variable_id not in valid_ids or rel.target_variable_id not in valid_ids:
            continue
        if rel.source_variable_id == rel.target_variable_id:
            continue
        if not include_associations and rel.relationship_type == "association_only":
            continue
        if not include_unreviewed and rel.validation_status == "rejected":
            continue
        if graph.has_edge(rel.source_variable_id, rel.target_variable_id):
            continue
        graph.add_edge(
            rel.source_variable_id,
            rel.target_variable_id,
            relationship_id=rel.relationship_id,
            polarity=rel.polarity,
            relationship_type=rel.relationship_type,
            evidence_ids=list(rel.evidence_ids),
            validation_status=rel.validation_status,
        )

    return graph
