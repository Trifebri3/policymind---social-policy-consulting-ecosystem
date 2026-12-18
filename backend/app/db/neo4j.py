"""Neo4j Knowledge Graph connection interface."""

from neo4j import Driver, GraphDatabase

from app.core.config import Settings
from app.core.logging import get_logger
from app.schemas.health import DatabaseStatus

logger = get_logger("policymind.db.neo4j")


class Neo4jManager:
    """Manages the official Neo4j driver lifecycle and connectivity checks."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._driver: Driver | None = None

    @property
    def driver(self) -> Driver:
        if self._driver is None:
            self._driver = GraphDatabase.driver(
                self._settings.neo4j_uri,
                auth=(self._settings.neo4j_user, self._settings.neo4j_password),
                connection_timeout=1.0,
                connection_acquisition_timeout=1.5,
                max_transaction_retry_time=0.5,
            )
        return self._driver

    def check_health(self) -> DatabaseStatus:
        """Verify live Neo4j connectivity via driver.verify_connectivity()."""
        try:
            self.driver.verify_connectivity()
            return DatabaseStatus(
                name="neo4j",
                status="connected",
                detail=self._settings.neo4j_uri,
            )
        except Exception as exc:
            logger.warning("Neo4j health check failed: %s", exc)
            return DatabaseStatus(
                name="neo4j",
                status="disconnected",
                detail=str(exc),
            )

    def close(self) -> None:
        """Close the Neo4j driver if initialized."""
        if self._driver is not None:
            self._driver.close()
            self._driver = None
