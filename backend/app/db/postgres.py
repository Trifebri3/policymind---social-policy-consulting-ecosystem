"""PostgreSQL relational database connection interface via SQLAlchemy."""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import Settings
from app.core.logging import get_logger
from app.schemas.health import DatabaseStatus

logger = get_logger("policymind.db.postgres")


class Base(DeclarativeBase):
    """Declarative base for future SQLAlchemy ORM models."""


class PostgresManager:
    """Manages SQLAlchemy engine, session factory, and health checks."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._engine: Engine | None = None
        self._session_factory: sessionmaker[Session] | None = None

    @property
    def engine(self) -> Engine:
        if self._engine is None:
            self._engine = create_engine(
                self._settings.postgres_dsn,
                pool_pre_ping=True,
                connect_args={"connect_timeout": 2},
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

    def get_session(self) -> Generator[Session, None, None]:
        """Yield a database session and close it cleanly."""
        session = self.session_factory()
        try:
            yield session
        finally:
            session.close()

    def check_health(self) -> DatabaseStatus:
        """Execute SELECT 1 to verify live PostgreSQL connectivity."""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return DatabaseStatus(
                name="postgresql",
                status="connected",
                detail=f"{self._settings.postgres_host}:{self._settings.postgres_port}/{self._settings.postgres_db}",
            )
        except Exception as exc:
            logger.warning("PostgreSQL health check failed: %s", exc)
            return DatabaseStatus(
                name="postgresql",
                status="disconnected",
                detail=str(exc),
            )

    def close(self) -> None:
        """Dispose the SQLAlchemy engine connection pool."""
        if self._engine is not None:
            self._engine.dispose()
            self._engine = None
            self._session_factory = None
