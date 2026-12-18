"""Optional Neo4j Graph Data Science (GDS) adapter with honest availability check."""

from typing import Any

from neo4j import Driver


class Neo4jGDSAdapter:
    """Checks Neo4j GDS plugin availability; falls back to NetworkX when unavailable."""

    def __init__(self, driver: Driver | None = None) -> None:
        self._driver = driver

    def status(self) -> dict[str, Any]:
        if self._driver is None:
            return {"backend": "neo4j_gds", "available": False, "reason": "No live Neo4j driver configured."}
        try:
            with self._driver.session() as session:
                row = session.run("CALL gds.version() YIELD version RETURN version").single()
                if row:
                    return {"backend": "neo4j_gds", "available": True, "version": row["version"]}
        except Exception as exc:
            return {"backend": "neo4j_gds", "available": False, "reason": str(exc)}
        return {"backend": "neo4j_gds", "available": False, "reason": "GDS not detected."}
