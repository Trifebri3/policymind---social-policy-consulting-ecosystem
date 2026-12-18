"""Unit tests for SQLAlchemy DatabaseManager and external store interfaces."""

from app.core.config import Settings
from app.db.database import DatabaseManager
from app.db.neo4j import Neo4jManager
from app.db.postgres import PostgresManager
from app.db.qdrant import QdrantManager


def test_sqlite_database_manager_connects_and_runs_select_1(test_settings: Settings) -> None:
    manager = DatabaseManager(test_settings)
    manager.create_tables()
    status = manager.check_health()
    assert status.name == "sqlite"
    assert status.status == "connected"
    manager.close()


def test_postgres_manager_reports_disconnected_when_unreachable(test_settings: Settings) -> None:
    manager = PostgresManager(test_settings)
    status = manager.check_health()
    assert status.name == "postgresql"
    assert status.status == "disconnected"
    assert len(status.detail) > 0
    manager.close()


def test_neo4j_manager_reports_disconnected_when_unreachable(test_settings: Settings) -> None:
    manager = Neo4jManager(test_settings)
    status = manager.check_health()
    assert status.name == "neo4j"
    assert status.status == "disconnected"
    assert len(status.detail) > 0
    manager.close()


def test_qdrant_manager_reports_disconnected_when_unreachable(test_settings: Settings) -> None:
    manager = QdrantManager(test_settings)
    status = manager.check_health()
    assert status.name == "qdrant"
    assert status.status == "disconnected"
    assert len(status.detail) > 0
    manager.close()
