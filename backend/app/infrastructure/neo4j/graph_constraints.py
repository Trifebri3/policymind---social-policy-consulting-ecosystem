"""Neo4j uniqueness constraints and index definitions for all 14 node types."""

from neo4j import Driver

from app.services.graph.node_registry import NODE_TYPES


def ensure_graph_constraints(driver: Driver) -> list[str]:
    """Create uniqueness constraints on `id` and lookup indexes in Neo4j."""
    applied: list[str] = []
    with driver.session() as session:
        for label in NODE_TYPES:
            c_name = f"uniq_{label.lower()}_id"
            cypher = (
                f"CREATE CONSTRAINT {c_name} IF NOT EXISTS "
                f"FOR (n:{label}) REQUIRE n.id IS UNIQUE"
            )
            session.run(cypher)
            applied.append(c_name)
    return applied
