"""Tests for Knowledge Graph relationships, directionality, endpoints, and provenance."""

import pytest

from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.services.graph.graph_repository import GraphRepositoryError, InMemoryGraphRepository
from app.services.graph.relationship_registry import GraphRelationshipRegistry


def test_relationship_registry_and_directionality():
    reg = GraphRelationshipRegistry()
    assert len(reg.relationship_types) == 13
    assert reg.is_valid("MAY_CONTRIBUTE_TO")
    assert reg.is_valid("CAUSES")

    repo = InMemoryGraphRepository()
    repo.upsert_node(GraphNodeSchema(id="CAU-1", canonical_name="Poor Drainage", node_type="Cause"))
    repo.upsert_node(GraphNodeSchema(id="ISS-1", canonical_name="Urban Flooding", node_type="Issue"))

    rel = repo.upsert_relationship(
        GraphRelationshipSchema(
            relationship_id="REL-1",
            source_node_id="CAU-1",
            target_node_id="ISS-1",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-1",
            evidence_id="EVD-1",
            causal_status="reported_causal_claim",
            validation_status="approved",
        )
    )
    assert rel.relationship_type == "MAY_CONTRIBUTE_TO"

    # Missing endpoint rejected
    with pytest.raises(GraphRepositoryError):
        repo.upsert_relationship(
            GraphRelationshipSchema(
                relationship_id="REL-BAD",
                source_node_id="CAU-MISSING",
                target_node_id="ISS-1",
                relationship_type="CAUSES",
                document_id="DOC-1",
            )
        )

    # Missing document provenance rejected
    with pytest.raises(GraphRepositoryError):
        repo.upsert_relationship(
            GraphRelationshipSchema(
                relationship_id="REL-NOPROV",
                source_node_id="CAU-1",
                target_node_id="ISS-1",
                relationship_type="CAUSES",
                document_id="",
            )
        )
