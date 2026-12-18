"""Knowledge Graph Analytics, Traversal, Centrality, Communities, and Visualization API (Sprint 4B)."""

import time

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse

from app.core.config import Settings
from app.db.neo4j import Neo4jManager
from app.infrastructure.neo4j.neo4j_client import Neo4jGraphClient
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.graph_analytics import (
    AnalyticsOverviewResponse,
    CentralityRequest,
    CentralityResponse,
    CommunityRequest,
    CommunityResponse,
    GraphExploreRequest,
    GraphExploreResponse,
    NodeCentralityScores,
)
from app.schemas.nlp.graph_traversal import (
    GraphPathsRequest,
    GraphPathsResponse,
    GraphTraverseRequest,
    GraphTraverseResponse,
)
from app.schemas.nlp.graph_visualization import GraphVisualizationResponse
from app.services.graph.graph_repository import GraphRepository, Neo4jGraphRepository
from app.services.graph_analytics.centrality_service import (
    get_single_node_centrality,
    run_centrality_analysis,
)
from app.services.graph_analytics.community_service import run_community_detection
from app.services.graph_analytics.graph_projection_service import (
    GraphAnalyticsError,
    project_subgraph,
)
from app.services.graph_analytics.path_service import find_multi_hop_paths
from app.services.graph_analytics.traversal_service import run_bounded_traversal
from app.services.graph_analytics.visualization_service import (
    build_visualization_subgraph,
    get_analytics_overview,
)

router = APIRouter(prefix="/graph", tags=["Graph Analytics"])


def get_graph_repo(request: Request) -> GraphRepository:
    graph_repo = getattr(request.app.state, "graph_repo", None)
    if graph_repo is None:
        neo4j_mgr: Neo4jManager = request.app.state.neo4j
        graph_repo = Neo4jGraphRepository(Neo4jGraphClient(neo4j_mgr.driver))
    return graph_repo


def _enforce_mode_auth(request: Request, mode: str) -> None:
    settings: Settings = request.app.state.settings
    if settings.app_env == "production" and mode == "exploration":
        raise GraphAnalyticsError(
            "AUTHORIZATION_REQUIRED",
            "Exploration of unvalidated candidates is disabled in production until RBAC auth is configured.",
            status_code=403,
        )


def _error_response(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.post("/traverse", response_model=GraphTraverseResponse, summary="Bounded BFS/DFS graph traversal")
def traverse_graph(
    payload: GraphTraverseRequest,
    request: Request,
    repo: GraphRepository = Depends(get_graph_repo),
):
    try:
        _enforce_mode_auth(request, payload.filters.mode)
        return run_bounded_traversal(repo, payload)
    except GraphAnalyticsError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.post("/paths", response_model=GraphPathsResponse, summary="Bounded multi-hop and shortest path discovery")
def find_paths(
    payload: GraphPathsRequest,
    request: Request,
    repo: GraphRepository = Depends(get_graph_repo),
):
    try:
        _enforce_mode_auth(request, payload.filters.mode)
        return find_multi_hop_paths(repo, payload)
    except GraphAnalyticsError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get("/nodes/{node_id}/centrality", response_model=NodeCentralityScores, summary="Single node centrality metrics")
def node_centrality(
    node_id: str,
    mode: str = Query(default="decision_support"),
    request: Request = None,  # type: ignore[assignment]
    repo: GraphRepository = Depends(get_graph_repo),
):
    try:
        if request is not None:
            _enforce_mode_auth(request, mode)
        return get_single_node_centrality(repo, node_id, mode=mode)
    except GraphAnalyticsError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.post("/analytics/centrality", response_model=CentralityResponse, summary="Subgraph centrality analysis")
def analytics_centrality(
    payload: CentralityRequest,
    request: Request,
    repo: GraphRepository = Depends(get_graph_repo),
):
    try:
        _enforce_mode_auth(request, payload.scope.mode)
        return run_centrality_analysis(repo, payload)
    except GraphAnalyticsError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.post("/analytics/communities", response_model=CommunityResponse, summary="Subgraph community detection")
def analytics_communities(
    payload: CommunityRequest,
    request: Request,
    repo: GraphRepository = Depends(get_graph_repo),
):
    try:
        _enforce_mode_auth(request, payload.scope.mode)
        return run_community_detection(repo, payload)
    except GraphAnalyticsError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.post("/explore", response_model=GraphExploreResponse, summary="Explore filtered Knowledge Graph subgraph")
def explore_graph(
    payload: GraphExploreRequest,
    request: Request,
    repo: GraphRepository = Depends(get_graph_repo),
):
    try:
        _enforce_mode_auth(request, payload.filters.mode)
        t0 = time.perf_counter()
        nodes, rels = project_subgraph(repo, payload.filters, max_nodes=payload.limit)
        return GraphExploreResponse(
            mode=payload.filters.mode,
            node_count=len(nodes),
            relationship_count=len(rels),
            nodes=nodes,
            relationships=rels,
            execution_ms=round((time.perf_counter() - t0) * 1000.0, 4),
        )
    except GraphAnalyticsError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get("/analytics/overview", response_model=AnalyticsOverviewResponse, summary="Network-level graph overview")
def analytics_overview(
    repo: GraphRepository = Depends(get_graph_repo),
) -> AnalyticsOverviewResponse:
    return get_analytics_overview(repo)


@router.get("/visualization/{node_id}", response_model=GraphVisualizationResponse, summary="Cytoscape.js visualization subgraph")
def visualization_subgraph(
    node_id: str,
    mode: str = Query(default="decision_support"),
    limit: int = Query(default=50, ge=1, le=200),
    request: Request = None,  # type: ignore[assignment]
    repo: GraphRepository = Depends(get_graph_repo),
):
    try:
        if request is not None:
            _enforce_mode_auth(request, mode)
        return build_visualization_subgraph(repo, center_node_id=node_id, mode=mode, limit=limit)
    except GraphAnalyticsError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)
