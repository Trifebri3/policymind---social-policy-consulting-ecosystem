"""Pytest fixtures for POLICYMIND Sprint 1 foundation tests."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    """Provide isolated Settings with temporary SQLite DB and log path."""
    db_file = tmp_path / "test_policymind.db"
    return Settings(
        app_name="POLICYMIND",
        app_version="0.1.0",
        app_env="test",
        debug=True,
        log_level="INFO",
        log_format="json",
        log_file_path=str(tmp_path / "test.log"),
        database_url=f"sqlite:///{db_file.as_posix()}",
        postgres_host="127.0.0.1",
        postgres_port=59999,
        neo4j_uri="bolt://127.0.0.1:59998",
        qdrant_host="127.0.0.1",
        qdrant_port=59997,
        classification_data_dir=str(tmp_path / "data" / "classification"),
        classification_models_dir=str(tmp_path / "models" / "classification"),
    )


@pytest.fixture
def client(test_settings: Settings):
    """Provide a FastAPI TestClient with lifespan context active."""
    app = create_app(settings=test_settings)
    with TestClient(app) as test_client:
        yield test_client
