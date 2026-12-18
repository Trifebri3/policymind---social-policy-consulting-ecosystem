"""Controlled subgraph projection service for analytics and exploration."""

from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.schemas.nlp.graph_analytics import ProjectionScope
from app.schemas.nlp.graph_traversal import GraphFilterSpec
from app.services.graph.graph_repository import GraphRepository
from app.services.graph_analytics.graph_filter_service import (
    node_matches_filter,
    relationship_matches_filter,
)


class GraphAnalyticsError(Exception):
    """Structured error raised by Sprint 4B graph analytics services."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


def scope_to_filter_spec(scope: ProjectionScope) -> GraphFilterSpec:
    domains = [scope.domain] if (scope.domain and scope.domain != "multi_domain") else None
    return GraphFilterSpec(
        domains=domains,
        validation_status=scope.validation_status,
        source_type=scope.source_type,
        node_types=scope.node_types,
        relationship_types=scope.relationship_types,
        mode=scope.mode,
    )


def project_subgraph(
    repo: GraphRepository,
    spec: GraphFilterSpec,
    max_nodes: int = 500,
) -> tuple[list[GraphNodeSchema], list[GraphRelationshipSchema]]:
    """Extract a bounded, governance-filtered subgraph from GraphRepository."""
    all_nodes, _ = repo.list_nodes(page=1, page_size=max_nodes)
    filtered_nodes = [n for n in all_nodes if node_matches_filter(n, spec)]
    node_ids = {n.id for n in filtered_nodes}

    all_rels, _ = repo.list_relationships(page=1, page_size=max_nodes * 4)
    filtered_rels = [
        r for r in all_rels
        if r.source_node_id in node_ids
        and r.target_node_id in node_ids
        and relationship_matches_filter(r, spec)
    ]
    return filtered_nodes, filtered_rels
