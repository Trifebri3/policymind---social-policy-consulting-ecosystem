"""Fixtures for Sprint 4A Knowledge Base, Outbox, Entity Resolution, and Graph tests."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app
from app.services.embeddings.model_registry import EmbeddingModelRegistry
from app.services.graph.graph_repository import InMemoryGraphRepository
from tests.nlp.retrieval.conftest import DeterministicTestEmbeddingBackend


@pytest.fixture
def kb_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "test_kb.db"
    return Settings(
        app_name="POLICYMIND",
        app_version="0.1.0",
        app_env="test",
        debug=True,
        log_level="INFO",
        log_format="json",
        log_file_path=str(tmp_path / "test_kb.log"),
        database_url=f"sqlite:///{db_file.as_posix()}",
        qdrant_use_in_memory=True,
        qdrant_collection="test_kb_chunks",
        postgres_host="127.0.0.1",
        postgres_port=59999,
        neo4j_uri="bolt://127.0.0.1:59998",
    )


@pytest.fixture
def kb_client(kb_settings: Settings):
    app = create_app(settings=kb_settings)
    app.state.graph_repo = InMemoryGraphRepository()
    app.state.embedding_backend = DeterministicTestEmbeddingBackend()
    app.state.embedding_model = EmbeddingModelRegistry().get("multilingual-e5-small-v1")
    with TestClient(app) as test_client:
        yield test_client
