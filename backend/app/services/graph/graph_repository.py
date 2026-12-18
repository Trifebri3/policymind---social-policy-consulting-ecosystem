"""Graph repository abstracting Neo4j and deterministic InMemoryGraphBackend."""

from abc import ABC, abstractmethod
from collections import Counter
from datetime import UTC, datetime

from app.infrastructure.neo4j.neo4j_client import Neo4jGraphClient
from app.schemas.nlp.graph import (
    ControlledGraphQueryRequest,
    GraphNodeSchema,
    GraphRelationshipSchema,
    GraphStatisticsResponse,
)
from app.services.graph.node_registry import NodeRegistry
from app.services.graph.relationship_registry import GraphRelationshipRegistry


class GraphRepositoryError(ValueError):
    """Raised on invalid graph operations (e.g., missing endpoints or unknown types)."""


class GraphRepository(ABC):
    """Abstract repository for Knowledge Graph CRUD and controlled queries."""

    @abstractmethod
    def upsert_node(self, node: GraphNodeSchema) -> GraphNodeSchema: ...

    @abstractmethod
    def upsert_relationship(self, rel: GraphRelationshipSchema) -> GraphRelationshipSchema: ...

    @abstractmethod
    def get_node(self, node_id: str) -> GraphNodeSchema | None: ...

    @abstractmethod
    def list_nodes(self, node_type: str | None = None, page: int = 1, page_size: int = 20) -> tuple[list[GraphNodeSchema], int]: ...

    @abstractmethod
    def list_relationships(
        self,
        relationship_type: str | None = None,
        validation_status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[GraphRelationshipSchema], int]: ...

    @abstractmethod
    def get_neighborhood(self, node_id: str) -> tuple[GraphNodeSchema, list[GraphNodeSchema], list[GraphRelationshipSchema]]: ...

    @abstractmethod
    def controlled_query(self, req: ControlledGraphQueryRequest) -> tuple[list[GraphNodeSchema], list[GraphRelationshipSchema]]: ...

    @abstractmethod
    def get_statistics(self) -> GraphStatisticsResponse: ...


class InMemoryGraphRepository(GraphRepository):
    """Deterministic in-memory graph store mirroring Neo4j constraints for offline testing."""

    def __init__(self) -> None:
        self._nodes: dict[str, GraphNodeSchema] = {}
        self._rels: dict[str, GraphRelationshipSchema] = {}
        self._node_reg = NodeRegistry()
        self._rel_reg = GraphRelationshipRegistry()

    def upsert_node(self, node: GraphNodeSchema) -> GraphNodeSchema:
        self._node_reg.validate(node.node_type)
        now = datetime.now(UTC)
        stored = node.model_copy(
            update={
                "created_at": node.created_at or now,
                "updated_at": now,
            }
        )
        self._nodes[stored.id] = stored
        return stored

    def upsert_relationship(self, rel: GraphRelationshipSchema) -> GraphRelationshipSchema:
        self._rel_reg.validate(rel.relationship_type)
        if rel.source_node_id not in self._nodes:
            raise GraphRepositoryError(f"Source node '{rel.source_node_id}' does not exist in graph.")
        if rel.target_node_id not in self._nodes:
            raise GraphRepositoryError(f"Target node '{rel.target_node_id}' does not exist in graph.")
        if not rel.document_id:
            raise GraphRepositoryError("Graph relationship must preserve document_id provenance.")

        now = datetime.now(UTC)
        stored = rel.model_copy(
            update={
                "created_at": rel.created_at or now,
                "updated_at": now,
            }
        )
        self._rels[stored.relationship_id] = stored
        return stored

    def get_node(self, node_id: str) -> GraphNodeSchema | None:
        return self._nodes.get(node_id)

    def list_nodes(self, node_type: str | None = None, page: int = 1, page_size: int = 20) -> tuple[list[GraphNodeSchema], int]:
        items = list(self._nodes.values())
        if node_type:
            items = [n for n in items if n.node_type == node_type]
        total = len(items)
        start = (page - 1) * page_size
        return items[start : start + page_size], total

    def list_relationships(
        self,
        relationship_type: str | None = None,
        validation_status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[GraphRelationshipSchema], int]:
        items = list(self._rels.values())
        if relationship_type:
            items = [r for r in items if r.relationship_type == relationship_type]
        if validation_status:
            items = [r for r in items if r.validation_status == validation_status]
        total = len(items)
        start = (page - 1) * page_size
        return items[start : start + page_size], total

    def get_neighborhood(self, node_id: str) -> tuple[GraphNodeSchema, list[GraphNodeSchema], list[GraphRelationshipSchema]]:
        center = self._nodes.get(node_id)
        if center is None:
            raise GraphRepositoryError(f"Node '{node_id}' not found.")
        rels = [
            r for r in self._rels.values()
            if r.source_node_id == node_id or r.target_node_id == node_id
        ]
        neighbor_ids = {
            r.target_node_id if r.source_node_id == node_id else r.source_node_id
            for r in rels
        }
        neighbors = [self._nodes[nid] for nid in neighbor_ids if nid in self._nodes]
        return center, neighbors, rels

    def controlled_query(self, req: ControlledGraphQueryRequest) -> tuple[list[GraphNodeSchema], list[GraphRelationshipSchema]]:
        if req.query_type == "nodes_by_type":
            nodes = [
                n for n in self._nodes.values()
                if (not req.node_type or n.node_type == req.node_type)
                and (not req.validation_status or n.validation_status == req.validation_status)
            ]
            return nodes[: req.limit], []

        if not req.node_id or req.node_id not in self._nodes:
            return [], []

        rels: list[GraphRelationshipSchema] = []
        if req.query_type == "factors_for_node":
            rels = [r for r in self._rels.values() if r.target_node_id == req.node_id]
        elif req.query_type == "impacts_of_node":
            rels = [r for r in self._rels.values() if r.source_node_id == req.node_id]
        elif req.query_type == "evidence_for_node":
            rels = [
                r for r in self._rels.values()
                if (r.source_node_id == req.node_id or r.target_node_id == req.node_id)
                and r.relationship_type == "SUPPORTED_BY"
            ]

        if req.validation_status:
            rels = [r for r in rels if r.validation_status == req.validation_status]
        rels = rels[: req.limit]

        node_ids = {req.node_id}
        for r in rels:
            node_ids.add(r.source_node_id)
            node_ids.add(r.target_node_id)
        nodes = [self._nodes[nid] for nid in node_ids if nid in self._nodes]
        return nodes, rels

    def get_statistics(self) -> GraphStatisticsResponse:
        by_type = Counter(n.node_type for n in self._nodes.values())
        by_rel = Counter(r.relationship_type for r in self._rels.values())
        return GraphStatisticsResponse(
            backend="in_memory_graph",
            connected=True,
            node_count=len(self._nodes),
            relationship_count=len(self._rels),
            nodes_by_type=dict(by_type),
            relationships_by_type=dict(by_rel),
        )


class Neo4jGraphRepository(GraphRepository):
    """Production Neo4j GraphRepository using strictly parameterized Cypher queries."""

    def __init__(self, client: Neo4jGraphClient) -> None:
        self._client = client
        self._node_reg = NodeRegistry()
        self._rel_reg = GraphRelationshipRegistry()

    def upsert_node(self, node: GraphNodeSchema) -> GraphNodeSchema:
        label = self._node_reg.validate(node.node_type)
        cypher = (
            f"MERGE (n:{label} {{id: $id}}) "
            "SET n.canonical_name = $canonical_name, "
            "n.description = $description, "
            "n.node_type = $node_type, "
            "n.domain = $domain, "
            "n.source_type = $source_type, "
            "n.validation_status = $validation_status, "
            "n.verification_status = $verification_status, "
            "n.publication_status = $publication_status, "
            "n.updated_at = datetime() "
            "RETURN n"
        )
        self._client.execute_write(cypher, node.model_dump(mode="json"))
        return node

    def upsert_relationship(self, rel: GraphRelationshipSchema) -> GraphRelationshipSchema:
        rel_type = self._rel_reg.validate(rel.relationship_type)
        cypher = (
            "MATCH (s {id: $source_node_id}) "
            "MATCH (t {id: $target_node_id}) "
            f"MERGE (s)-[r:{rel_type} {{id: $relationship_id}}]->(t) "
            "SET r.evidence_id = $evidence_id, "
            "r.document_id = $document_id, "
            "r.claim_id = $claim_id, "
            "r.causal_status = $causal_status, "
            "r.validation_status = $validation_status, "
            "r.temporal_scope = $temporal_scope, "
            "r.geographic_scope = $geographic_scope, "
            "r.algorithm_version = $algorithm_version, "
            "r.reviewer_id = $reviewer_id, "
            "r.updated_at = datetime() "
            "RETURN r"
        )
        rows = self._client.execute_write(cypher, rel.model_dump(mode="json"))
        if not rows:
            raise GraphRepositoryError("Source or target node not found in Neo4j.")
        return rel

    def get_node(self, node_id: str) -> GraphNodeSchema | None:
        rows = self._client.execute_read("MATCH (n {id: $id}) RETURN properties(n) AS props", {"id": node_id})
        if not rows:
            return None
        return GraphNodeSchema(**rows[0]["props"])

    def list_nodes(self, node_type: str | None = None, page: int = 1, page_size: int = 20) -> tuple[list[GraphNodeSchema], int]:
        skip = (page - 1) * page_size
        if node_type:
            label = self._node_reg.validate(node_type)
            rows = self._client.execute_read(
                f"MATCH (n:{label}) RETURN properties(n) AS props SKIP $skip LIMIT $limit",
                {"skip": skip, "limit": page_size},
            )
            cnt = self._client.execute_read(f"MATCH (n:{label}) RETURN count(n) AS c")[0]["c"]
        else:
            rows = self._client.execute_read(
                "MATCH (n) RETURN properties(n) AS props SKIP $skip LIMIT $limit",
                {"skip": skip, "limit": page_size},
            )
            cnt = self._client.execute_read("MATCH (n) RETURN count(n) AS c")[0]["c"]
        return [GraphNodeSchema(**r["props"]) for r in rows], int(cnt)

    def list_relationships(
        self,
        relationship_type: str | None = None,
        validation_status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[GraphRelationshipSchema], int]:
        skip = (page - 1) * page_size
        rel_clause = f":{self._rel_reg.validate(relationship_type)}" if relationship_type else ""
        where = "WHERE r.validation_status = $vs " if validation_status else ""
        params = {"vs": validation_status, "skip": skip, "limit": page_size}
        rows = self._client.execute_read(
            f"MATCH (s)-[r{rel_clause}]->(t) {where}"
            "RETURN s.id AS src, t.id AS dst, type(r) AS rtype, properties(r) AS props SKIP $skip LIMIT $limit",
            params,
        )
        items = [
            GraphRelationshipSchema(
                relationship_id=r["props"]["id"],
                source_node_id=r["src"],
                target_node_id=r["dst"],
                relationship_type=r["rtype"],
                document_id=r["props"].get("document_id", ""),
                evidence_id=r["props"].get("evidence_id"),
                claim_id=r["props"].get("claim_id"),
                causal_status=r["props"].get("causal_status", "association"),
                validation_status=r["props"].get("validation_status", "unvalidated"),
            )
            for r in rows
        ]
        return items, len(items)

    def get_neighborhood(self, node_id: str) -> tuple[GraphNodeSchema, list[GraphNodeSchema], list[GraphRelationshipSchema]]:
        center = self.get_node(node_id)
        if center is None:
            raise GraphRepositoryError(f"Node '{node_id}' not found.")
        rows = self._client.execute_read(
            "MATCH (c {id: $id})-[r]-(m) "
            "RETURN properties(m) AS mprops, startNode(r).id AS src, endNode(r).id AS dst, type(r) AS rtype, properties(r) AS rprops",
            {"id": node_id},
        )
        neighbors: dict[str, GraphNodeSchema] = {}
        rels: list[GraphRelationshipSchema] = []
        for r in rows:
            m = GraphNodeSchema(**r["mprops"])
            neighbors[m.id] = m
            rels.append(
                GraphRelationshipSchema(
                    relationship_id=r["rprops"]["id"],
                    source_node_id=r["src"],
                    target_node_id=r["dst"],
                    relationship_type=r["rtype"],
                    document_id=r["rprops"].get("document_id", ""),
                    evidence_id=r["rprops"].get("evidence_id"),
                    causal_status=r["rprops"].get("causal_status", "association"),
                    validation_status=r["rprops"].get("validation_status", "unvalidated"),
                )
            )
        return center, list(neighbors.values()), rels

    def controlled_query(self, req: ControlledGraphQueryRequest) -> tuple[list[GraphNodeSchema], list[GraphRelationshipSchema]]:
        if req.query_type == "nodes_by_type":
            nodes, _ = self.list_nodes(node_type=req.node_type, page=1, page_size=req.limit)
            return nodes, []
        if not req.node_id:
            return [], []
        center, neighbors, rels = self.get_neighborhood(req.node_id)
        if req.validation_status:
            rels = [r for r in rels if r.validation_status == req.validation_status]
        return [center] + neighbors, rels[: req.limit]

    def get_statistics(self) -> GraphStatisticsResponse:
        if not self._client.verify_connectivity():
            return GraphStatisticsResponse(backend="neo4j", connected=False, node_count=0, relationship_count=0)
        nc = self._client.execute_read("MATCH (n) RETURN count(n) AS c")[0]["c"]
        rc = self._client.execute_read("MATCH ()-[r]->() RETURN count(r) AS c")[0]["c"]
        return GraphStatisticsResponse(backend="neo4j", connected=True, node_count=int(nc), relationship_count=int(rc))
