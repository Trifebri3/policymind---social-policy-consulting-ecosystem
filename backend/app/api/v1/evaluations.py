"""Agent Evaluation, Reliability & Benchmarking API endpoints (Sprint 8C)."""

from fastapi import APIRouter, Depends, Header, Query, Request
from sqlalchemy.orm import Session

from app.api.v1.orchestration import _err
from app.core.config import Settings
from app.db.database import get_db
from app.evaluation.engine import EvaluationEngine, EvaluationError
from app.evaluation.schemas import (
    AgentQualitySummarySchema,
    BenchmarkRunRequest,
    ConsistencyEvaluationRequest,
    ConsistencyEvaluationSchema,
    EvaluationMetricSchema,
    EvaluationReportSchema,
    EvaluationRunCreateRequest,
    EvaluationRunSchema,
    EvaluationSuiteCreateRequest,
    EvaluationSuiteSchema,
    GroundingEvaluationRequest,
    GroundingEvaluationSchema,
    ReliabilityEvaluationRequest,
    ReliabilityEvaluationResponse,
    VersionComparisonSchema,
)

router = APIRouter(prefix="/evaluations", tags=["Agent Evaluation & Benchmarking"])


def get_evaluation_engine(
    request: Request,
    db: Session = Depends(get_db),
) -> EvaluationEngine:
    settings: Settings = request.app.state.settings
    return EvaluationEngine(settings=settings, db=db)


@router.post("/suites", response_model=EvaluationSuiteSchema, summary="Create an evaluation suite")
def create_suite(
    payload: EvaluationSuiteCreateRequest,
    x_tenant_id: str | None = Header(default=None),
    engine: EvaluationEngine = Depends(get_evaluation_engine),
):
    req = (
        payload.model_copy(update={"tenant_id": x_tenant_id})
        if x_tenant_id is not None and payload.tenant_id == "default_tenant"
        else payload
    )
    try:
        return engine.create_suite(req)
    except EvaluationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/suites", response_model=list[EvaluationSuiteSchema], summary="List evaluation suites")
def list_suites(
    x_tenant_id: str | None = Header(default=None),
    engine: EvaluationEngine = Depends(get_evaluation_engine),
) -> list[EvaluationSuiteSchema]:
    return engine.list_suites(tenant_id=x_tenant_id)


@router.post("/runs", response_model=EvaluationRunSchema, summary="Execute an evaluation run")
def create_run(
    payload: EvaluationRunCreateRequest,
    x_tenant_id: str | None = Header(default=None),
    engine: EvaluationEngine = Depends(get_evaluation_engine),
):
    req = (
        payload.model_copy(update={"tenant_id": x_tenant_id})
        if x_tenant_id is not None and payload.tenant_id == "default_tenant"
        else payload
    )
    try:
        return engine.run_evaluation(req)
    except EvaluationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/runs", response_model=list[EvaluationRunSchema], summary="List evaluation runs")
def list_runs(
    x_tenant_id: str | None = Header(default=None),
    engine: EvaluationEngine = Depends(get_evaluation_engine),
) -> list[EvaluationRunSchema]:
    return engine.list_runs(tenant_id=x_tenant_id)


@router.get("/runs/{run_id}", response_model=EvaluationRunSchema, summary="Get evaluation run details")
def get_run(
    run_id: str,
    x_tenant_id: str | None = Header(default=None),
    engine: EvaluationEngine = Depends(get_evaluation_engine),
):
    try:
        return engine.get_run(run_id, tenant_id=x_tenant_id)
    except EvaluationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/runs/{run_id}/metrics", response_model=list[EvaluationMetricSchema], summary="Get metrics for an evaluation run")
def get_run_metrics(
    run_id: str,
    x_tenant_id: str | None = Header(default=None),
    engine: EvaluationEngine = Depends(get_evaluation_engine),
):
    try:
        return engine.get_run_metrics(run_id, tenant_id=x_tenant_id)
    except EvaluationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/agents", response_model=list[AgentQualitySummarySchema], summary="Get per-agent quality assessments")
def list_agent_quality(
    x_tenant_id: str | None = Header(default=None),
    engine: EvaluationEngine = Depends(get_evaluation_engine),
) -> list[AgentQualitySummarySchema]:
    return engine.get_agent_quality_summaries(tenant_id=x_tenant_id)


@router.post("/grounding", response_model=GroundingEvaluationSchema, summary="Evaluate evidence grounding & hallucinations")
def evaluate_grounding(
    payload: GroundingEvaluationRequest,
    x_tenant_id: str | None = Header(default=None),
    engine: EvaluationEngine = Depends(get_evaluation_engine),
):
    req = (
        payload.model_copy(update={"tenant_id": x_tenant_id})
        if x_tenant_id is not None and payload.tenant_id == "default_tenant"
        else payload
    )
    return engine.evaluate_grounding(req)


@router.post("/consistency", response_model=ConsistencyEvaluationSchema, summary="Evaluate cross-agent consistency")
def evaluate_consistency(
    payload: ConsistencyEvaluationRequest,
    x_tenant_id: str | None = Header(default=None),
    engine: EvaluationEngine = Depends(get_evaluation_engine),
):
    req = (
        payload.model_copy(update={"tenant_id": x_tenant_id})
        if x_tenant_id is not None and payload.tenant_id == "default_tenant"
        else payload
    )
    return engine.evaluate_consistency(req)


@router.post("/reliability", response_model=ReliabilityEvaluationResponse, summary="Run controlled reliability scenarios (test-only)")
def evaluate_reliability(
    payload: ReliabilityEvaluationRequest,
    x_tenant_id: str | None = Header(default=None),
    engine: EvaluationEngine = Depends(get_evaluation_engine),
):
    req = (
        payload.model_copy(update={"tenant_id": x_tenant_id})
        if x_tenant_id is not None and payload.tenant_id == "default_tenant"
        else payload
    )
    try:
        return engine.evaluate_reliability(req)
    except EvaluationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post("/benchmark", response_model=EvaluationRunSchema, summary="Run a versioned benchmark")
def run_benchmark(
    payload: BenchmarkRunRequest,
    x_tenant_id: str | None = Header(default=None),
    engine: EvaluationEngine = Depends(get_evaluation_engine),
):
    req = (
        payload.model_copy(update={"tenant_id": x_tenant_id})
        if x_tenant_id is not None and payload.tenant_id == "default_tenant"
        else payload
    )
    try:
        return engine.run_benchmark(req)
    except EvaluationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/comparisons", response_model=list[VersionComparisonSchema], summary="Compare evaluation runs across versions")
def compare_runs(
    baseline_run_id: str | None = Query(default=None),
    candidate_run_id: str | None = Query(default=None),
    x_tenant_id: str | None = Header(default=None),
    engine: EvaluationEngine = Depends(get_evaluation_engine),
):
    try:
        return engine.compare_runs(
            baseline_run_id=baseline_run_id,
            candidate_run_id=candidate_run_id,
            tenant_id=x_tenant_id,
        )
    except EvaluationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/reports/{report_id}", response_model=EvaluationReportSchema, summary="Get structured evaluation report")
def get_evaluation_report(
    report_id: str,
    x_tenant_id: str | None = Header(default=None),
    engine: EvaluationEngine = Depends(get_evaluation_engine),
):
    try:
        return engine.get_report(report_id, tenant_id=x_tenant_id)
    except EvaluationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)
