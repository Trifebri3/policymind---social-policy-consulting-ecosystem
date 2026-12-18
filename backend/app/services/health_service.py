"""Health service encapsulating liveness and readiness logic."""

from datetime import datetime, timezone

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import DatabaseManager, get_db
from app.db.neo4j import Neo4jManager
from app.db.qdrant import QdrantManager
from app.schemas.health import HealthResponse, ReadinessResponse


class HealthService:
    """Service layer for application health and database readiness checks."""

    def __init__(
        self,
        settings: Settings,
        db_manager: DatabaseManager,
        db_session: Session,
        neo4j_manager: Neo4jManager | None = None,
        qdrant_manager: QdrantManager | None = None,
    ) -> None:
        self._settings = settings
        self._db_manager = db_manager
        self._db_session = db_session
        self._neo4j_manager = neo4j_manager
        self._qdrant_manager = qdrant_manager

    def get_liveness(self) -> HealthResponse:
        """Return application liveness status."""
        return HealthResponse(
            status="healthy",
            application=self._settings.app_name,
            version=self._settings.app_version,
        )

    def get_readiness(self) -> ReadinessResponse:
        """Check connectivity to the configured primary database and optional stores."""
        primary_status = self._db_manager.check_health(self._db_session)
        databases = [primary_status]

        if self._neo4j_manager is not None:
            databases.append(self._neo4j_manager.check_health())
        if self._qdrant_manager is not None:
            databases.append(self._qdrant_manager.check_health())

        overall = "ready" if primary_status.status == "connected" else "degraded"
        return ReadinessResponse(
            status=overall,
            application=self._settings.app_name,
            version=self._settings.app_version,
            environment=self._settings.app_env,
            timestamp=datetime.now(timezone.utc).isoformat(),
            databases=databases,
        )


def get_health_service(
    request: Request,
    db: Session = Depends(get_db),
) -> HealthService:
    """Dependency provider for HealthService."""
    return HealthService(
        settings=request.app.state.settings,
        db_manager=request.app.state.db,
        db_session=db,
        neo4j_manager=getattr(request.app.state, "neo4j", None),
        qdrant_manager=getattr(request.app.state, "qdrant", None),
    )
