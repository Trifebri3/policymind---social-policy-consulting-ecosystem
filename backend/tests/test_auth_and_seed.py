"""Tests for database-backed authentication and idempotent seeding."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.database import DatabaseManager
from app.db.seed import seed_all


def test_seed_is_idempotent_and_login_works(client: TestClient, test_settings: Settings) -> None:
    mgr = DatabaseManager(test_settings)
    session = mgr.session_factory()
    try:
        first = seed_all(session)
        assert first["users_added"] == 3
        assert first["documents_added"] == 2

        second = seed_all(session)
        assert second["users_added"] == 0
        assert second["documents_added"] == 0
    finally:
        session.close()
        mgr.close()

    ok_res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@policymind.id", "password": "admin123"},
    )
    assert ok_res.status_code == 200
    data = ok_res.json()
    assert data["email"] == "admin@policymind.id"
    assert data["auth_source"] == "backend"
    assert "organization_admin" in data["roles"]

    bad_res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@policymind.id", "password": "wrong-password"},
    )
    assert bad_res.status_code == 401
