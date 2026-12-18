"""Fixtures for Sprint 6A SDG & National Policy Alignment tests."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app
from app.schemas.nlp.graph import GraphNodeSchema
from app.services.graph.graph_repository import InMemoryGraphRepository


def build_alignment_graph() -> InMemoryGraphRepository:
    repo = InMemoryGraphRepository()
    repo.upsert_node(
        GraphNodeSchema(
            id="ISS-FOD",
            canonical_name="Ketahanan Pangan Pedesaan",
            node_type="Issue",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        )
    )
    return repo


@pytest.fixture()
def align_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "align_test.db"
    return Settings(
        app_env="test",
        database_url=f"sqlite:///{db_file.as_posix()}",
        qdrant_use_in_memory=True,
    )


@pytest.fixture()
def align_client(align_settings: Settings):
    app = create_app(align_settings)
    with TestClient(app) as client:
        app.state.graph_repo = build_alignment_graph()
        yield client
