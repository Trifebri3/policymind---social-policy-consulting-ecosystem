"""Tests for Knowledge Graph NodeRegistry and node uniqueness."""

import pytest

from app.schemas.nlp.graph import GraphNodeSchema
from app.services.graph.graph_repository import InMemoryGraphRepository
from app.services.graph.node_registry import NodeRegistry


def test_node_registry_14_types_and_entity_mapping():
    reg = NodeRegistry()
    assert len(reg.node_types) == 14
    assert reg.map_entity_type("ISSUE") == "Issue"
    assert reg.map_entity_type("LOCATION") == "Location"
    assert reg.map_entity_type("GOVERNMENT") == "Entity"

    with pytest.raises(ValueError):
        reg.validate("InvalidNodeType")


def test_graph_node_upsert_uniqueness():
    repo = InMemoryGraphRepository()
    n1 = repo.upsert_node(GraphNodeSchema(id="ISS-1", canonical_name="Urban Flooding", node_type="Issue"))
    n2 = repo.upsert_node(GraphNodeSchema(id="ISS-1", canonical_name="Urban Flooding Updated", node_type="Issue"))
    assert n2.canonical_name == "Urban Flooding Updated"
    items, total = repo.list_nodes()
    assert total == 1
    assert items[0].id == n1.id
