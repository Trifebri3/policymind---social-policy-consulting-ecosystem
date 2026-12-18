"""Parameterized Neo4j client wrapper for transaction-safe graph operations."""

import time
from typing import Any

from neo4j import Driver

from app.infrastructure.neo4j.graph_constraints import ensure_graph_constraints


class Neo4jGraphClient:
    """Executes parameterized Cypher queries over a Neo4j Driver with fast-fail circuit breaker."""

    _CIRCUIT_OPEN_SECONDS = 60.0

    def __init__(self, driver: Driver) -> None:
        self._driver = driver
        self._unavailable_until: float = 0.0

    def _ensure_available(self) -> None:
        if time.monotonic() < self._unavailable_until:
            raise ConnectionError("Neo4j circuit open (offline fallback active)")

    def _trip_circuit(self) -> None:
        self._unavailable_until = time.monotonic() + self._CIRCUIT_OPEN_SECONDS

    def verify_connectivity(self) -> bool:
        try:
            self._driver.verify_connectivity()
            self._unavailable_until = 0.0
            return True
        except Exception:
            self._trip_circuit()
            return False

    def init_constraints(self) -> list[str]:
        self._ensure_available()
        try:
            return ensure_graph_constraints(self._driver)
        except Exception:
            self._trip_circuit()
            raise

    def execute_write(self, cypher: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        self._ensure_available()
        try:
            with self._driver.session() as session:
                return session.execute_write(lambda tx: [dict(r) for r in tx.run(cypher, params or {})])
        except Exception:
            self._trip_circuit()
            raise

    def execute_read(self, cypher: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        self._ensure_available()
        try:
            with self._driver.session() as session:
                return session.execute_read(lambda tx: [dict(r) for r in tx.run(cypher, params or {})])
        except Exception:
            self._trip_circuit()
            raise
