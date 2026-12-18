"""Unit tests for FastAPI root and /api/v1/health endpoints."""

from fastapi.testclient import TestClient


def test_root_endpoint(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["application"] == "POLICYMIND"
    assert data["version"] == "0.1.0"
    assert data["status"] == "running"
    assert data["docs"] == "/docs"
    assert data["health"] == "/api/v1/health"


def test_health_endpoint_exact_contract(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "application": "POLICYMIND",
        "version": "0.1.0",
    }


def test_readiness_endpoint_sqlite_connected(client: TestClient) -> None:
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["application"] == "POLICYMIND"
    db_map = {db["name"]: db for db in data["databases"]}
    assert db_map["sqlite"]["status"] == "connected"
    assert db_map["neo4j"]["status"] == "disconnected"
    assert db_map["qdrant"]["status"] == "disconnected"
