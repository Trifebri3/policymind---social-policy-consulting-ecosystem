"""Qdrant Vector Database connection interface."""

from qdrant_client import QdrantClient

from app.core.config import Settings
from app.core.logging import get_logger
from app.schemas.health import DatabaseStatus

logger = get_logger("policymind.db.qdrant")


class QdrantManager:
    """Manages QdrantClient lifecycle and connectivity checks."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: QdrantClient | None = None

    @property
    def client(self) -> QdrantClient:
        if self._client is None:
            if self._settings.qdrant_use_in_memory:
                self._client = QdrantClient(":memory:")
            else:
                self._client = QdrantClient(
                    host=self._settings.qdrant_host,
                    port=self._settings.qdrant_port,
                    timeout=2.0,
                )
        return self._client

    def check_health(self) -> DatabaseStatus:
        """Query Qdrant collections endpoint to verify live connectivity."""
        try:
            self.client.get_collections()
            return DatabaseStatus(
                name="qdrant",
                status="connected",
                detail=f"{self._settings.qdrant_host}:{self._settings.qdrant_port}",
            )
        except Exception as exc:
            logger.warning("Qdrant health check failed: %s", exc)
            return DatabaseStatus(
                name="qdrant",
                status="disconnected",
                detail=str(exc),
            )

    def close(self) -> None:
        """Close Qdrant client connection if initialized."""
        if self._client is not None:
            self._client.close()
            self._client = None
