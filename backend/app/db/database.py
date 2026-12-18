"""SQLAlchemy database abstraction and session management."""

from collections.abc import Generator
from typing import Any

from fastapi import Request
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import Settings
from app.core.logging import get_logger
from app.schemas.health import DatabaseStatus

logger = get_logger("policymind.db.database")


class Base(DeclarativeBase):
    """Declarative base for SQLAlchemy ORM models."""


class DatabaseManager:
    """Manages SQLAlchemy engine and session lifecycle (SQLite & PostgreSQL ready)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._engine: Engine | None = None
        self._session_factory: sessionmaker[Session] | None = None

    @property
    def engine(self) -> Engine:
        if self._engine is None:
            url = self._settings.database_url
            connect_args: dict[str, Any] = {}
            if url.startswith("sqlite"):
                connect_args["check_same_thread"] = False
            elif url.startswith("postgresql") or url.startswith("mysql"):
                connect_args["connect_timeout"] = 5

            self._engine = create_engine(
                url,
                pool_pre_ping=True,
                connect_args=connect_args,
            )
        return self._engine

    @property
    def session_factory(self) -> sessionmaker[Session]:
        if self._session_factory is None:
            self._session_factory = sessionmaker(
                bind=self.engine,
                autoflush=False,
                autocommit=False,
            )
        return self._session_factory

    def create_tables(self) -> None:
        """Create registered SQLAlchemy tables if they do not exist."""
        import app.db.models  # noqa: F401

        Base.metadata.create_all(bind=self.engine)

    def check_health(self, session: Session | None = None) -> DatabaseStatus:
        """Verify live relational database connectivity with SELECT 1."""
        url = self._settings.database_url
        if url.startswith("sqlite"):
            backend_name = "sqlite"
        elif url.startswith("mysql"):
            backend_name = "mysql"
        else:
            backend_name = "postgresql"
        try:
            if session is not None:
                session.execute(text("SELECT 1"))
            else:
                with self.engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
            return DatabaseStatus(
                name=backend_name,
                status="connected",
                detail="SELECT 1 succeeded",
            )
        except Exception as exc:
            logger.warning("Database health check failed (%s): %s", backend_name, exc)
            return DatabaseStatus(
                name=backend_name,
                status="disconnected",
                detail=str(exc),
            )

    def close(self) -> None:
        """Dispose the SQLAlchemy engine connection pool."""
        if self._engine is not None:
            self._engine.dispose()
            self._engine = None
            self._session_factory = None


def get_db(request: Request) -> Generator[Session, None, None]:
    """FastAPI dependency that yields a managed SQLAlchemy Session."""
    db_manager: DatabaseManager = request.app.state.db
    session = db_manager.session_factory()
    try:
        yield session
    finally:
        session.close()
