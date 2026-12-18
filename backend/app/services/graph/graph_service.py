"""Knowledge Graph query and inspection service."""

from app.schemas.nlp.graph import (
    ControlledGraphQueryRequest,
    ControlledGraphQueryResponse,
    GraphNeighborhoodResponse,
    GraphNodeSchema,
    GraphStatisticsResponse,
    PaginatedGraphNodesResponse,
    PaginatedGraphRelationshipsResponse,
)
from app.services.graph.graph_repository import GraphRepository, GraphRepositoryError


class GraphServiceError(Exception):
    """Structured error raised by GraphService."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


class GraphService:
    """Service layer for controlled Knowledge Graph queries and provenance inspection."""

    def __init__(self, repo: GraphRepository) -> None:
        self._repo = repo

    def list_nodes(self, node_type: str | None = None, page: int = 1, page_size: int = 20) -> PaginatedGraphNodesResponse:
        try:
            items, total = self._repo.list_nodes(node_type=node_type, page=page, page_size=page_size)
        except ValueError as exc:
            raise GraphServiceError("INVALID_NODE_TYPE", str(exc), 400) from exc
        return PaginatedGraphNodesResponse(items=items, total=total, page=page, page_size=page_size)

    def get_node(self, node_id: str) -> GraphNodeSchema:
        node = self._repo.get_node(node_id)
        if node is None:
            raise GraphServiceError("GRAPH_NODE_NOT_FOUND", f"Graph node '{node_id}' not found.", 404)
        return node

    def list_relationships(
        self,
        relationship_type: str | None = None,
        validation_status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedGraphRelationshipsResponse:
        try:
            items, total = self._repo.list_relationships(
                relationship_type=relationship_type,
                validation_status=validation_status,
                page=page,
                page_size=page_size,
            )
        except ValueError as exc:
            raise GraphServiceError("INVALID_RELATIONSHIP_TYPE", str(exc), 400) from exc
        return PaginatedGraphRelationshipsResponse(items=items, total=total, page=page, page_size=page_size)

    def get_neighborhood(self, node_id: str) -> GraphNeighborhoodResponse:
        try:
            center, neighbors, rels = self._repo.get_neighborhood(node_id)
        except GraphRepositoryError as exc:
            raise GraphServiceError("GRAPH_NODE_NOT_FOUND", str(exc), 404) from exc
        return GraphNeighborhoodResponse(center_node=center, neighbors=neighbors, relationships=rels)

    def controlled_query(self, request: ControlledGraphQueryRequest) -> ControlledGraphQueryResponse:
        try:
            nodes, rels = self._repo.controlled_query(request)
        except ValueError as exc:
            raise GraphServiceError("INVALID_GRAPH_QUERY", str(exc), 400) from exc
        return ControlledGraphQueryResponse(
            query_type=request.query_type,
            nodes=nodes,
            relationships=rels,
        )

    def get_statistics(self) -> GraphStatisticsResponse:
        return self._repo.get_statistics()
