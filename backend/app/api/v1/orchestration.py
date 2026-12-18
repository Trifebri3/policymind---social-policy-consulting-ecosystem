"""Multi-Agent Orchestration API endpoints (Sprint 8A)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.db.neo4j import Neo4jManager
from app.infrastructure.neo4j.neo4j_client import Neo4jGraphClient
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.orchestration import (
    AgentDefinitionSchema,
    AgentExecutionLogSchema,
    OrchestrationApprovalRequest,
    OrchestrationApprovalSchema,
    OrchestrationRunRequest,
    OrchestrationRunResponse,
    PaginatedOrchestrationRunsResponse,
    ToolDefinitionSchema,
)
from app.services.graph.graph_repository import Neo4jGraphRepository
from app.services.orchestration.orchestration_service import (
    OrchestrationError,
    OrchestrationService,
)

router = APIRouter(prefix="/orchestration", tags=["Multi-Agent Orchestration"])


def get_orchestration_service(
    request: Request,
    db: Session = Depends(get_db),
) -> OrchestrationService:
    settings: Settings = request.app.state.settings
    graph_repo = getattr(request.app.state, "graph_repo", None)
    if graph_repo is None:
        neo4j_mgr: Neo4jManager = request.app.state.neo4j
        graph_repo = Neo4jGraphRepository(Neo4jGraphClient(neo4j_mgr.driver))
    return OrchestrationService(settings=settings, db=db, graph_repo=graph_repo)


def _err(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.get("/agents", response_model=list[AgentDefinitionSchema], summary="List registered domain agents")
def list_agents(service: OrchestrationService = Depends(get_orchestration_service)) -> list[AgentDefinitionSchema]:
    return service.get_agents()


@router.get("/tools", response_model=list[ToolDefinitionSchema], summary="List registered structured agent tools")
def list_tools(service: OrchestrationService = Depends(get_orchestration_service)) -> list[ToolDefinitionSchema]:
    return service.get_tools()


@router.get("/models/ollama", summary="Check local Ollama LLM router status")
def ollama_status(service: OrchestrationService = Depends(get_orchestration_service)) -> dict[str, object]:
    return service.check_ollama_status()


@router.post("/runs", response_model=OrchestrationRunResponse, summary="Execute LangGraph multi-agent workflow")
def create_run(
    payload: OrchestrationRunRequest,
    service: OrchestrationService = Depends(get_orchestration_service),
) -> OrchestrationRunResponse:
    return service.run_workflow(payload)


@router.get("/runs", response_model=PaginatedOrchestrationRunsResponse, summary="List orchestration workflow runs")
def list_runs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: OrchestrationService = Depends(get_orchestration_service),
) -> PaginatedOrchestrationRunsResponse:
    return service.list_runs(page=page, page_size=page_size)


@router.get("/runs/{run_id}", response_model=OrchestrationRunResponse, summary="Get orchestration run state")
def get_run(run_id: str, service: OrchestrationService = Depends(get_orchestration_service)):
    try:
        return service.get_run(run_id)
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/runs/{run_id}/logs", response_model=list[AgentExecutionLogSchema], summary="Get agent execution logs")
def get_logs(run_id: str, service: OrchestrationService = Depends(get_orchestration_service)):
    try:
        return service.get_logs(run_id)
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post(
    "/runs/{run_id}/approve",
    response_model=OrchestrationApprovalSchema,
    summary="Human-in-the-loop approval for paused orchestration run",
)
def approve_run(
    run_id: str,
    payload: OrchestrationApprovalRequest,
    service: OrchestrationService = Depends(get_orchestration_service),
):
    try:
        return service.approve_run(run_id, payload)
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)
