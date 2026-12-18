"""Fixtures for Sprint 7A Program Registry & Program Matching tests."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app
from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.services.graph.graph_repository import InMemoryGraphRepository


def build_program_graph() -> InMemoryGraphRepository:
    repo = InMemoryGraphRepository()
    repo.upsert_node(
        GraphNodeSchema(
            id="ISS-FOD-7A",
            canonical_name="Ketahanan Pangan Pedesaan",
            node_type="Issue",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        )
    )
    repo.upsert_node(
        GraphNodeSchema(
            id="CAU-IRR-7A",
            canonical_name="Keterbatasan Akses Air Irigasi",
            node_type="Cause",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        )
    )
    repo.upsert_relationship(
        GraphRelationshipSchema(
            relationship_id="R-7A-1",
            source_node_id="CAU-IRR-7A",
            target_node_id="ISS-FOD-7A",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-7A-1",
            evidence_id="EVD-7A-1",
            causal_status="reported_causal_claim",
            validation_status="approved",
        )
    )
    return repo


@pytest.fixture()
def prog_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "prog_test.db"
    return Settings(
        app_env="test",
        database_url=f"sqlite:///{db_file.as_posix()}",
        qdrant_use_in_memory=True,
    )


@pytest.fixture()
def prog_client(prog_settings: Settings):
    app = create_app(prog_settings)
    with TestClient(app) as client:
        app.state.graph_repo = build_program_graph()
        yield client
