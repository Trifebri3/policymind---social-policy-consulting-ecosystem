"""Fixtures for Sprint 6B Intervention Design tests."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app
from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.services.graph.graph_repository import InMemoryGraphRepository


def build_intervention_graph() -> InMemoryGraphRepository:
    repo = InMemoryGraphRepository()
    repo.upsert_node(
        GraphNodeSchema(
            id="ISS-FOD-6B",
            canonical_name="Rendahnya Produktivitas Pertanian",
            node_type="Issue",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        )
    )
    repo.upsert_node(
        GraphNodeSchema(
            id="CAU-SOIL",
            canonical_name="Degradasi Kualitas Tanah",
            node_type="Cause",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        )
    )
    repo.upsert_relationship(
        GraphRelationshipSchema(
            relationship_id="R-SOIL-6B",
            source_node_id="CAU-SOIL",
            target_node_id="ISS-FOD-6B",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-6B-1",
            evidence_id="EVD-6B-1",
            causal_status="reported_causal_claim",
            validation_status="approved",
        )
    )
    return repo


@pytest.fixture()
def int_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "int_test.db"
    return Settings(
        app_env="test",
        database_url=f"sqlite:///{db_file.as_posix()}",
        qdrant_use_in_memory=True,
    )


@pytest.fixture()
def int_client(int_settings: Settings):
    app = create_app(int_settings)
    with TestClient(app) as client:
        app.state.graph_repo = build_intervention_graph()
        yield client
