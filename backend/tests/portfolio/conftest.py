"""Fixtures for Sprint 7B Program Portfolio Optimization tests."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app


@pytest.fixture()
def port_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "port_test.db"
    return Settings(
        app_env="test",
        database_url=f"sqlite:///{db_file.as_posix()}",
        qdrant_use_in_memory=True,
    )


@pytest.fixture()
def port_client(port_settings: Settings):
    app = create_app(port_settings)
    with TestClient(app) as client:
        yield client
