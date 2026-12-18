"""Deterministic graph fixtures for Sprint 4B analytics, traversal, and visualization tests."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app
from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.services.graph.graph_repository import InMemoryGraphRepository


def build_deterministic_graph() -> InMemoryGraphRepository:
    """Build a deterministic multi-domain graph fixture with approved, unvalidated, and isolated nodes."""
    repo = InMemoryGraphRepository()

    nodes = [
        GraphNodeSchema(id="CAU-CLM", canonical_name="Climate Variability", node_type="Cause", domain="environment", validation_status="approved", source_type="uploaded_document"),
        GraphNodeSchema(id="CAU-WTR", canonical_name="Water Scarcity", node_type="Cause", domain="environment", validation_status="approved", source_type="uploaded_document"),
        GraphNodeSchema(id="ISS-FOD", canonical_name="Food Insecurity", node_type="Issue", domain="food_security", validation_status="approved", source_type="uploaded_document"),
        GraphNodeSchema(id="IMP-YLD", canonical_name="Declining Crop Yield", node_type="Impact", domain="food_security", validation_status="approved", source_type="uploaded_document"),
        GraphNodeSchema(id="PRG-IRR", canonical_name="Irrigation Rehabilitation", node_type="Program", domain="food_security", validation_status="approved", source_type="uploaded_document"),
        GraphNodeSchema(id="LOC-BDG", canonical_name="Kabupaten Bandung", node_type="Location", domain="food_security", validation_status="approved", source_type="uploaded_document"),
        GraphNodeSchema(id="ISS-ISO", canonical_name="Isolated Issue", node_type="Issue", domain="health", validation_status="approved", source_type="uploaded_document"),
        GraphNodeSchema(id="CAU-UNV", canonical_name="Unvalidated Factor", node_type="Cause", domain="environment", validation_status="unvalidated", source_type="extracted"),
        GraphNodeSchema(id="ISS-SYN", canonical_name="Synthetic Test Issue", node_type="Issue", domain="environment", validation_status="approved", source_type="synthetic"),
    ]
    for n in nodes:
        repo.upsert_node(n)

    rels = [
        GraphRelationshipSchema(
            relationship_id="R-1", source_node_id="CAU-CLM", target_node_id="CAU-WTR",
            relationship_type="MAY_CONTRIBUTE_TO", document_id="DOC-1", evidence_id="EVD-1",
            causal_status="reported_causal_claim", validation_status="approved",
            temporal_scope="2025-2026", geographic_scope="Kabupaten Bandung",
        ),
        GraphRelationshipSchema(
            relationship_id="R-2", source_node_id="CAU-WTR", target_node_id="IMP-YLD",
            relationship_type="AFFECTS", document_id="DOC-1", evidence_id="EVD-2",
            causal_status="reported_causal_claim", validation_status="approved",
            temporal_scope="2025-2026", geographic_scope="Kabupaten Bandung",
        ),
        GraphRelationshipSchema(
            relationship_id="R-3", source_node_id="IMP-YLD", target_node_id="ISS-FOD",
            relationship_type="MAY_CONTRIBUTE_TO", document_id="DOC-2", evidence_id="EVD-3",
            causal_status="reported_causal_claim", validation_status="approved",
            temporal_scope="2025-2026", geographic_scope="Kabupaten Bandung",
        ),
        GraphRelationshipSchema(
            relationship_id="R-4", source_node_id="CAU-CLM", target_node_id="ISS-FOD",
            relationship_type="ASSOCIATED_WITH", document_id="DOC-2", evidence_id=None,
            causal_status="association", validation_status="approved",
            temporal_scope="2025-2026", geographic_scope="Kabupaten Bandung",
        ),
        GraphRelationshipSchema(
            relationship_id="R-5", source_node_id="PRG-IRR", target_node_id="ISS-FOD",
            relationship_type="MITIGATES", document_id="DOC-3", evidence_id="EVD-4",
            causal_status="association", validation_status="approved",
            temporal_scope="2026", geographic_scope="Kabupaten Bandung",
        ),
        GraphRelationshipSchema(
            relationship_id="R-6", source_node_id="ISS-FOD", target_node_id="LOC-BDG",
            relationship_type="LOCATED_IN", document_id="DOC-3", evidence_id="EVD-5",
            causal_status="association", validation_status="approved",
            temporal_scope="2026", geographic_scope="Kabupaten Bandung",
        ),
        GraphRelationshipSchema(
            relationship_id="R-UNV", source_node_id="CAU-UNV", target_node_id="ISS-FOD",
            relationship_type="MAY_CONTRIBUTE_TO", document_id="DOC-4", evidence_id=None,
            causal_status="reported_causal_claim", validation_status="unvalidated",
        ),
    ]
    for r in rels:
        repo.upsert_relationship(r)

    return repo


@pytest.fixture
def graph_repo() -> InMemoryGraphRepository:
    return build_deterministic_graph()


@pytest.fixture
def analytics_client(tmp_path: Path, graph_repo: InMemoryGraphRepository):
    db_file = tmp_path / "test_analytics.db"
    settings = Settings(
        app_name="POLICYMIND",
        app_version="0.1.0",
        app_env="test",
        debug=True,
        log_level="INFO",
        log_format="json",
        log_file_path=str(tmp_path / "test_analytics.log"),
        database_url=f"sqlite:///{db_file.as_posix()}",
        postgres_host="127.0.0.1",
        postgres_port=59999,
        neo4j_uri="bolt://127.0.0.1:59998",
        qdrant_host="127.0.0.1",
        qdrant_port=59997,
    )
    app = create_app(settings=settings)
    app.state.graph_repo = graph_repo
    with TestClient(app) as test_client:
        yield test_client
