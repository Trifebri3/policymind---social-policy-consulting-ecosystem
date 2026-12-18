"""Knowledge Graph inspection and controlled query API endpoints (Sprint 4A)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse

from app.db.neo4j import Neo4jManager
from app.infrastructure.neo4j.neo4j_client import Neo4jGraphClient
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.graph import (
    ControlledGraphQueryRequest,
    ControlledGraphQueryResponse,
    GraphNeighborhoodResponse,
    GraphNodeSchema,
    GraphStatisticsResponse,
    PaginatedGraphNodesResponse,
    PaginatedGraphRelationshipsResponse,
)
from app.services.graph.graph_repository import Neo4jGraphRepository
from app.services.graph.graph_service import GraphService, GraphServiceError

router = APIRouter(prefix="/graph", tags=["Knowledge Graph"])


def get_graph_service(request: Request) -> GraphService:
    graph_repo = getattr(request.app.state, "graph_repo", None)
    if graph_repo is None:
        neo4j_mgr: Neo4jManager = request.app.state.neo4j
        graph_repo = Neo4jGraphRepository(Neo4jGraphClient(neo4j_mgr.driver))
    return GraphService(repo=graph_repo)


def _error_response(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.get("/nodes", response_model=PaginatedGraphNodesResponse, summary="List Knowledge Graph nodes")
def list_nodes(
    node_type: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: GraphService = Depends(get_graph_service),
):
    try:
        return service.list_nodes(node_type=node_type, page=page, page_size=page_size)
    except GraphServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get("/nodes/{node_id}", response_model=GraphNodeSchema, summary="Get Knowledge Graph node details")
def get_node(
    node_id: str,
    service: GraphService = Depends(get_graph_service),
):
    try:
        return service.get_node(node_id)
    except GraphServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get("/relationships", response_model=PaginatedGraphRelationshipsResponse, summary="List Knowledge Graph relationships")
def list_relationships(
    relationship_type: str | None = Query(default=None),
    validation_status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: GraphService = Depends(get_graph_service),
):
    try:
        return service.list_relationships(
            relationship_type=relationship_type,
            validation_status=validation_status,
            page=page,
            page_size=page_size,
        )
    except GraphServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get("/neighborhood/{node_id}", response_model=GraphNeighborhoodResponse, summary="Get node neighborhood")
def get_neighborhood(
    node_id: str,
    service: GraphService = Depends(get_graph_service),
):
    try:
        return service.get_neighborhood(node_id)
    except GraphServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.post("/query", response_model=ControlledGraphQueryResponse, summary="Execute controlled Knowledge Graph query")
def controlled_query(
    payload: ControlledGraphQueryRequest,
    service: GraphService = Depends(get_graph_service),
):
    try:
        return service.controlled_query(payload)
    except GraphServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get("/statistics", response_model=GraphStatisticsResponse, summary="Get Knowledge Graph statistics")
def graph_statistics(
    service: GraphService = Depends(get_graph_service),
) -> GraphStatisticsResponse:
    return service.get_statistics()
