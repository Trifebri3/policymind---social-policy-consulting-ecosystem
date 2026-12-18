"""Unit tests for configuration management."""

from app.core.config import Settings, get_settings


def test_settings_defaults_and_dsn(monkeypatch) -> None:
    monkeypatch.setenv("POSTGRES_HOST", "db.local")
    monkeypatch.setenv("POSTGRES_PORT", "5433")
    monkeypatch.setenv("POSTGRES_DB", "pm_db")
    monkeypatch.setenv("POSTGRES_USER", "pm_user")
    monkeypatch.setenv("POSTGRES_PASSWORD", "secret")

    settings = Settings()
    assert settings.app_name == "POLICYMIND"
    assert settings.postgres_dsn == "postgresql+psycopg://pm_user:secret@db.local:5433/pm_db"


def test_get_settings_returns_cached_instance() -> None:
    get_settings.cache_clear()
    s1 = get_settings()
    s2 = get_settings()
    assert s1 is s2
    get_settings.cache_clear()
