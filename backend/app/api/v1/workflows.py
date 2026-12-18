"""Workflow & Agent Registry API endpoints (Sprint 8A Section 9/15 contract)."""

from typing import Any

from fastapi import APIRouter, Depends, Header, Query

from app.api.v1.orchestration import _err, get_orchestration_service
from app.schemas.nlp.orchestration import (
    AgentDefinitionSchema,
    AgentExecutionLogSchema,
    OrchestrationApprovalRequest,
    OrchestrationApprovalSchema,
    OrchestrationRunRequest,
    OrchestrationRunResponse,
    PaginatedOrchestrationRunsResponse,
)
from app.services.orchestration.orchestration_service import (
    OrchestrationError,
    OrchestrationService,
)

workflows_router = APIRouter(prefix="/workflows", tags=["Workflows"])
agents_router = APIRouter(prefix="/agents", tags=["Agents"])


@workflows_router.post("/analyses", response_model=OrchestrationRunResponse, summary="Start workflow analysis")
def start_workflow_analysis(
    payload: OrchestrationRunRequest,
    service: OrchestrationService = Depends(get_orchestration_service),
) -> OrchestrationRunResponse:
    return service.run_workflow(payload)


@workflows_router.get("/analyses", response_model=PaginatedOrchestrationRunsResponse, summary="List workflow analyses")
def list_workflow_analyses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    x_tenant_id: str | None = Header(default=None),
    service: OrchestrationService = Depends(get_orchestration_service),
) -> PaginatedOrchestrationRunsResponse:
    return service.list_runs(page=page, page_size=page_size, tenant_id=x_tenant_id)


@workflows_router.get("/analyses/{analysis_id}", response_model=OrchestrationRunResponse, summary="Get workflow analysis")
def get_workflow_analysis(
    analysis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: OrchestrationService = Depends(get_orchestration_service),
):
    try:
        return service.get_run(analysis_id, tenant_id=x_tenant_id)
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@workflows_router.get("/analyses/{analysis_id}/status", summary="Get workflow execution status")
def get_workflow_status(
    analysis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: OrchestrationService = Depends(get_orchestration_service),
):
    try:
        run = service.get_run(analysis_id, tenant_id=x_tenant_id)
        return {
            "run_id": run.run_id,
            "tenant_id": run.state.tenant_id,
            "project_id": run.state.project_id,
            "status": run.status,
            "current_step": run.current_step,
            "approval_status": run.approval_status,
            "checkpoints": service.repo.list_checkpoints(analysis_id),
        }
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@workflows_router.get("/analyses/{analysis_id}/nodes", summary="Get status of each workflow node")
def get_workflow_nodes(
    analysis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: OrchestrationService = Depends(get_orchestration_service),
):
    try:
        logs = service.get_logs(analysis_id, tenant_id=x_tenant_id)
        return [
            {
                "agent_name": l.agent_name,
                "step_order": l.step_order,
                "status": l.status,
                "retry_count": l.retry_count,
                "duration_ms": l.duration_ms,
            }
            for l in logs
        ]
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@workflows_router.get("/analyses/{analysis_id}/logs", response_model=list[AgentExecutionLogSchema], summary="Get workflow logs")
def get_workflow_logs(
    analysis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: OrchestrationService = Depends(get_orchestration_service),
):
    try:
        return service.get_logs(analysis_id, tenant_id=x_tenant_id)
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@workflows_router.post("/analyses/{analysis_id}/resume", response_model=OrchestrationApprovalSchema, summary="Resume paused workflow")
def resume_workflow(
    analysis_id: str,
    payload: OrchestrationApprovalRequest,
    x_tenant_id: str | None = Header(default=None),
    service: OrchestrationService = Depends(get_orchestration_service),
):
    try:
        return service.approve_run(analysis_id, payload, tenant_id=x_tenant_id)
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@workflows_router.post("/analyses/{analysis_id}/cancel", response_model=OrchestrationRunResponse, summary="Cancel workflow")
def cancel_workflow(
    analysis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: OrchestrationService = Depends(get_orchestration_service),
):
    try:
        return service.cancel_run(analysis_id, tenant_id=x_tenant_id)
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@workflows_router.post("/analyses/{analysis_id}/retry", response_model=OrchestrationRunResponse, summary="Retry failed workflow stages from checkpoint")
def retry_workflow(
    analysis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: OrchestrationService = Depends(get_orchestration_service),
):
    try:
        return service.retry_run(analysis_id, tenant_id=x_tenant_id)
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@workflows_router.get("/analyses/{analysis_id}/reviews", summary="List pending human reviews for workflow")
def list_workflow_reviews(
    analysis_id: str,
    x_tenant_id: str | None = Header(default=None),
    service: OrchestrationService = Depends(get_orchestration_service),
):
    try:
        run = service.get_run(analysis_id, tenant_id=x_tenant_id)
        return {
            "analysis_id": analysis_id,
            "approval_status": run.approval_status,
            "pending": run.status == "awaiting_human_approval",
        }
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@workflows_router.post(
    "/analyses/{analysis_id}/reviews/{review_id}",
    response_model=OrchestrationApprovalSchema,
    summary="Submit human review decision for workflow",
)
def submit_workflow_review(
    analysis_id: str,
    review_id: str,
    payload: OrchestrationApprovalRequest,
    x_tenant_id: str | None = Header(default=None),
    service: OrchestrationService = Depends(get_orchestration_service),
):
    try:
        return service.approve_run(analysis_id, payload, tenant_id=x_tenant_id)
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@agents_router.get("", response_model=list[AgentDefinitionSchema], summary="List registered agents")
def list_agents_endpoint(service: OrchestrationService = Depends(get_orchestration_service)) -> list[AgentDefinitionSchema]:
    return service.get_agents()


@agents_router.get("/{agent_id}", response_model=AgentDefinitionSchema, summary="Get agent details")
def get_agent_endpoint(agent_id: str, service: OrchestrationService = Depends(get_orchestration_service)):
    try:
        return service.get_agent(agent_id)
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@agents_router.get(
    "/{agent_id}/executions",
    response_model=list[AgentExecutionLogSchema],
    summary="Get execution history for an agent",
)
def get_agent_executions_endpoint(agent_id: str, service: OrchestrationService = Depends(get_orchestration_service)):
    try:
        return service.get_agent_executions(agent_id)
    except OrchestrationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)
