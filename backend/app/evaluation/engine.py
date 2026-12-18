"""Central EvaluationEngine orchestrating suites, runs, domain evaluators, comparisons, and reports."""

from datetime import datetime, timezone
import time
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import (
    AgentQualityAssessmentRecord,
    ConsistencyAssessmentRecord,
    EvaluationMetricRecord,
    EvaluationReportRecord,
    EvaluationResultRecord,
    EvaluationRunRecord,
    EvaluationSuiteRecord,
    EvaluationVersionRecord,
    EvidenceGroundingAssessmentRecord,
    ModelComparisonRecord,
    PerformanceMeasurementRecord,
    ReliabilityTestRecord,
)
from app.evaluation.benchmark.manager import BenchmarkManager
from app.evaluation.evaluators.consistency import evaluate_cross_agent_consistency
from app.evaluation.evaluators.domain import (
    evaluate_intervention_agent,
    evaluate_knowledge_graph_agent,
    evaluate_policy_alignment_agent,
    evaluate_portfolio_solver,
    evaluate_program_matching_agent,
    evaluate_research_agent,
    evaluate_root_cause_agent,
    evaluate_system_thinking_agent,
    evaluate_workflow_and_synthesis,
)
from app.evaluation.evaluators.evidence import evaluate_evidence_grounding
from app.evaluation.evaluators.nlp import evaluate_nlp_samples
from app.evaluation.registry import EvaluatorRegistry, EvaluatorSpec, METRIC_CATALOG
from app.evaluation.reliability.suite import run_reliability_scenario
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
from app.services.orchestration.agent_registry import AGENT_REGISTRY


class EvaluationError(Exception):
    """Structured error raised by Sprint 8C Evaluation Engine."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


def build_default_registry() -> EvaluatorRegistry:
    reg = EvaluatorRegistry()
    reg.register(
        EvaluatorSpec("nlp", "nlp", "Classification, NER exact-span, Relation, Attribution"),
        evaluate_nlp_samples,
    )
    reg.register(EvaluatorSpec("research", "research", "Query & retrieval precision"), evaluate_research_agent)
    reg.register(
        EvaluatorSpec("knowledge_graph", "knowledge_graph", "Entity resolution & relation validity"),
        evaluate_knowledge_graph_agent,
    )
    reg.register(
        EvaluatorSpec("root_cause", "root_cause", "Expert agreement & evidence traceability"),
        evaluate_root_cause_agent,
    )
    reg.register(
        EvaluatorSpec("system_thinking", "system_thinking", "Causal loop detection & polarity"),
        evaluate_system_thinking_agent,
    )
    reg.register(
        EvaluatorSpec("policy_alignment", "policy_alignment", "SDG & policy alignment precision"),
        evaluate_policy_alignment_agent,
    )
    reg.register(
        EvaluatorSpec("intervention", "intervention", "Intervention relevance & feasibility"),
        evaluate_intervention_agent,
    )
    reg.register(
        EvaluatorSpec("program_matching", "program_matching", "Program Precision@K & Recall@K"),
        evaluate_program_matching_agent,
    )
    reg.register(
        EvaluatorSpec("portfolio", "portfolio", "OR-Tools vs brute-force solver verification"),
        evaluate_portfolio_solver,
    )
    reg.register(
        EvaluatorSpec("workflow", "workflow", "Workflow completion & schema validity"),
        evaluate_workflow_and_synthesis,
    )
    return reg


class EvaluationEngine:
    """Centralized evaluation, reliability, benchmarking, and reporting engine."""

    def __init__(self, settings: Settings, db: Session) -> None:
        self.settings = settings
        self.db = db
        self.registry = build_default_registry()
        self.benchmarks = BenchmarkManager(db)

    def create_suite(self, req: EvaluationSuiteCreateRequest) -> EvaluationSuiteSchema:
        if self.settings.app_env == "production":
            raise EvaluationError(
                "AUTHORIZATION_REQUIRED",
                "Creating evaluation suites requires authenticated authorization in production.",
                403,
            )
        suite_id = f"SUITE-{uuid.uuid4().hex[:10].upper()}"
        eval_names = req.evaluator_names or ["nlp", "portfolio", "workflow"]
        rec = EvaluationSuiteRecord(
            suite_id=suite_id,
            tenant_id=req.tenant_id,
            name=req.name,
            domain=req.domain,
            description=req.description,
            evaluator_names_json=eval_names,
            version=req.version,
            created_by=req.created_by,
        )
        self.db.add(rec)
        self.db.add(
            EvaluationVersionRecord(
                version_id=f"EVER-{uuid.uuid4().hex[:10].upper()}",
                suite_id=suite_id,
                version_tag=req.version,
                snapshot_json={"evaluator_names": eval_names, "domain": req.domain},
            )
        )
        self.db.commit()
        self.db.refresh(rec)
        return self._to_suite_schema(rec)

    def list_suites(self, tenant_id: str | None = None) -> list[EvaluationSuiteSchema]:
        stmt = select(EvaluationSuiteRecord)
        if tenant_id is not None:
            stmt = stmt.where(EvaluationSuiteRecord.tenant_id == tenant_id)
        rows = self.db.execute(stmt.order_by(EvaluationSuiteRecord.created_at.desc())).scalars().all()
        return [self._to_suite_schema(r) for r in rows]

    def run_evaluation(self, req: EvaluationRunCreateRequest) -> EvaluationRunSchema:
        suite = self.db.execute(
            select(EvaluationSuiteRecord).where(EvaluationSuiteRecord.suite_id == req.suite_id)
        ).scalar_one_or_none()
        if suite is None:
            raise EvaluationError("SUITE_NOT_FOUND", f"Evaluation suite '{req.suite_id}' not found.", 404)
        if suite.tenant_id != req.tenant_id:
            raise EvaluationError("TENANT_ACCESS_DENIED", "Cross-tenant suite execution denied.", 403)

        t0 = time.perf_counter()
        started_at = datetime.now(timezone.utc)
        run_id = f"ERUN-{uuid.uuid4().hex[:10].upper()}"
        agent_versions = {a.agent_name: "1.0.0" for a in AGENT_REGISTRY}
        prompt_versions = {a.agent_name: "prompt-8c-v1" for a in AGENT_REGISTRY}
        tool_versions = {t: "1.0.0" for a in AGENT_REGISTRY for t in a.tools}

        run_rec = EvaluationRunRecord(
            run_id=run_id,
            suite_id=suite.suite_id,
            tenant_id=req.tenant_id,
            dataset_version=req.dataset_version,
            model_version=req.model_version,
            agent_versions_json=agent_versions,
            prompt_versions_json=prompt_versions,
            tool_versions_json=tool_versions,
            workflow_version=req.workflow_version,
            knowledge_snapshot=req.knowledge_snapshot,
            graph_snapshot=req.graph_snapshot,
            configuration_json=req.configuration,
            random_seed=req.random_seed,
            execution_status="completed",
            started_at=started_at,
        )
        self.db.add(run_rec)
        self.db.flush()

        metrics_out: list[EvaluationMetricSchema] = []
        summary_by_eval: dict[str, dict[str, float]] = {}

        for eval_name in suite.evaluator_names_json:
            entry = self.registry.get(eval_name)
            if entry is None:
                continue
            _, fn = entry
            m_dict = fn(req.samples)
            summary_by_eval[eval_name] = m_dict
            for m_name, m_val in m_dict.items():
                mid = f"EMET-{uuid.uuid4().hex[:10].upper()}"
                unit = METRIC_CATALOG[m_name].unit if m_name in METRIC_CATALOG else "score"
                self.db.add(
                    EvaluationMetricRecord(
                        metric_id=mid,
                        run_id=run_id,
                        evaluator_name=eval_name,
                        metric_name=m_name,
                        metric_value=float(m_val),
                        unit=unit,
                    )
                )
                metrics_out.append(
                    EvaluationMetricSchema(
                        metric_id=mid,
                        run_id=run_id,
                        evaluator_name=eval_name,
                        metric_name=m_name,
                        metric_value=float(m_val),
                        unit=unit,
                    )
                )

            self.db.add(
                AgentQualityAssessmentRecord(
                    assessment_id=f"AQA-{uuid.uuid4().hex[:10].upper()}",
                    run_id=run_id,
                    tenant_id=req.tenant_id,
                    agent_name=eval_name,
                    metrics_json=m_dict,
                    status="evaluated",
                )
            )

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        run_rec.completed_at = datetime.now(timezone.utc)

        self.db.add(
            PerformanceMeasurementRecord(
                measurement_id=f"PERF-{uuid.uuid4().hex[:10].upper()}",
                run_id=run_id,
                component_name="evaluation_engine",
                latency_ms=elapsed_ms,
            )
        )
        self.db.add(
            EvaluationResultRecord(
                result_id=f"ERES-{uuid.uuid4().hex[:10].upper()}",
                run_id=run_id,
                summary_json=summary_by_eval,
                passed=True,
            )
        )

        report_id = f"ERPT-{uuid.uuid4().hex[:10].upper()}"
        report_schema = EvaluationReportSchema(
            report_id=report_id,
            run_id=run_id,
            tenant_id=req.tenant_id,
            evaluation_scope=f"Suite '{suite.name}' ({suite.domain})",
            system_version=req.workflow_version,
            dataset_version=req.dataset_version,
            methodology="Deterministic metric computation, solver verification, and provenance checks.",
            metric_definitions={k: v.description for k, v in METRIC_CATALOG.items()},
            results=summary_by_eval,
            failure_cases=[],
            limitations=["Functional benchmark metrics do not substitute for expert validation on field documents."],
            recommendations=["Review low-coverage domains with domain experts prior to production deployment."],
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(
            EvaluationReportRecord(
                report_id=report_id,
                run_id=run_id,
                tenant_id=req.tenant_id,
                report_json=report_schema.model_dump(mode="json"),
            )
        )
        self.db.commit()
        self.db.refresh(run_rec)

        return self._to_run_schema(run_rec, metrics_out, report_id=report_id)

    def list_runs(self, tenant_id: str | None = None) -> list[EvaluationRunSchema]:
        stmt = select(EvaluationRunRecord)
        if tenant_id is not None:
            stmt = stmt.where(EvaluationRunRecord.tenant_id == tenant_id)
        rows = self.db.execute(stmt.order_by(EvaluationRunRecord.started_at.desc())).scalars().all()
        return [self._to_run_schema(r, self._load_metrics(r.run_id), self._find_report_id(r.run_id)) for r in rows]

    def get_run(self, run_id: str, tenant_id: str | None = None) -> EvaluationRunSchema:
        rec = self.db.execute(
            select(EvaluationRunRecord).where(EvaluationRunRecord.run_id == run_id)
        ).scalar_one_or_none()
        if rec is None:
            raise EvaluationError("EVALUATION_RUN_NOT_FOUND", f"Evaluation run '{run_id}' not found.", 404)
        if tenant_id is not None and rec.tenant_id != tenant_id:
            raise EvaluationError("TENANT_ACCESS_DENIED", "Cross-tenant evaluation run access denied.", 403)
        return self._to_run_schema(rec, self._load_metrics(run_id), self._find_report_id(run_id))

    def get_run_metrics(self, run_id: str, tenant_id: str | None = None) -> list[EvaluationMetricSchema]:
        self.get_run(run_id, tenant_id=tenant_id)
        return self._load_metrics(run_id)

    def get_agent_quality_summaries(self, tenant_id: str | None = None) -> list[AgentQualitySummarySchema]:
        summaries: list[AgentQualitySummarySchema] = []
        for agent in AGENT_REGISTRY:
            stmt = select(AgentQualityAssessmentRecord).where(
                AgentQualityAssessmentRecord.agent_name == agent.agent_name
            )
            if tenant_id is not None:
                stmt = stmt.where(AgentQualityAssessmentRecord.tenant_id == tenant_id)
            latest = self.db.execute(
                stmt.order_by(AgentQualityAssessmentRecord.created_at.desc()).limit(1)
            ).scalar_one_or_none()
            summaries.append(
                AgentQualitySummarySchema(
                    agent_name=agent.agent_name,
                    status=latest.status if latest else "not_evaluated",
                    metrics=latest.metrics_json if latest else {},
                    notes=latest.notes if latest else agent.description,
                )
            )
        return summaries

    def evaluate_grounding(self, req: GroundingEvaluationRequest) -> GroundingEvaluationSchema:
        overall, findings = evaluate_evidence_grounding(self.db, req.statements)
        gid = f"GRD-{uuid.uuid4().hex[:10].upper()}"
        counts = {
            "supported": sum(1 for f in findings if f.status == "supported"),
            "partially_supported": sum(1 for f in findings if f.status == "partially_supported"),
            "unsupported": sum(1 for f in findings if f.status == "unsupported"),
            "contradicted": sum(1 for f in findings if f.status == "contradicted"),
            "not_assessed": sum(1 for f in findings if f.status == "not_assessed"),
        }
        rec = EvidenceGroundingAssessmentRecord(
            grounding_id=gid,
            tenant_id=req.tenant_id,
            workflow_run_id=req.workflow_run_id,
            overall_status=overall,
            supported_count=counts["supported"],
            partially_supported_count=counts["partially_supported"],
            unsupported_count=counts["unsupported"],
            contradicted_count=counts["contradicted"],
            not_assessed_count=counts["not_assessed"],
            findings_json=[f.model_dump(mode="json") for f in findings],
        )
        self.db.add(rec)
        self.db.commit()
        self.db.refresh(rec)
        return GroundingEvaluationSchema(
            grounding_id=gid,
            tenant_id=req.tenant_id,
            workflow_run_id=req.workflow_run_id,
            overall_status=overall,
            supported_count=counts["supported"],
            partially_supported_count=counts["partially_supported"],
            unsupported_count=counts["unsupported"],
            contradicted_count=counts["contradicted"],
            not_assessed_count=counts["not_assessed"],
            findings=findings,
            created_at=rec.created_at,
        )

    def evaluate_consistency(self, req: ConsistencyEvaluationRequest) -> ConsistencyEvaluationSchema:
        overall, checks = evaluate_cross_agent_consistency(req.payload)
        cid = f"CON-{uuid.uuid4().hex[:10].upper()}"
        rec = ConsistencyAssessmentRecord(
            consistency_id=cid,
            tenant_id=req.tenant_id,
            workflow_run_id=req.workflow_run_id,
            overall_consistent=overall,
            checks_json=[c.model_dump(mode="json") for c in checks],
        )
        self.db.add(rec)
        self.db.commit()
        self.db.refresh(rec)
        return ConsistencyEvaluationSchema(
            consistency_id=cid,
            tenant_id=req.tenant_id,
            workflow_run_id=req.workflow_run_id,
            overall_consistent=overall,
            checks=checks,
            created_at=rec.created_at,
        )

    def evaluate_reliability(self, req: ReliabilityEvaluationRequest) -> ReliabilityEvaluationResponse:
        if self.settings.app_env == "production":
            raise EvaluationError(
                "PRODUCTION_FAILURE_INJECTION_BLOCKED",
                "Controlled failure injection is strictly prohibited in production.",
                403,
            )
        results = []
        for scenario in req.scenarios:
            res = run_reliability_scenario(scenario, self.settings)
            self.db.add(
                ReliabilityTestRecord(
                    test_id=res.test_id,
                    tenant_id=req.tenant_id,
                    scenario=res.scenario,
                    passed=res.passed,
                    graceful_degradation=res.graceful_degradation,
                    false_success_prevented=res.false_success_prevented,
                    details_json=res.details,
                )
            )
            results.append(res)
        self.db.commit()
        return ReliabilityEvaluationResponse(
            tenant_id=req.tenant_id,
            total_scenarios=len(results),
            passed_count=sum(1 for r in results if r.passed),
            results=results,
        )

    def run_benchmark(self, req: BenchmarkRunRequest) -> EvaluationRunSchema:
        if self.settings.app_env == "production":
            raise EvaluationError(
                "AUTHORIZATION_REQUIRED",
                "Benchmark creation requires authenticated authorization in production.",
                403,
            )
        ds = self.benchmarks.register_dataset(
            name=f"{req.benchmark_type}-benchmark",
            domain=req.benchmark_type,
            dataset_version=req.dataset_version,
            tenant_id=req.tenant_id,
            samples=req.samples,
        )
        suite = self.create_suite(
            EvaluationSuiteCreateRequest(
                name=f"Benchmark: {req.benchmark_type}",
                domain=req.benchmark_type,
                evaluator_names=[req.benchmark_type]
                if self.registry.get(req.benchmark_type)
                else ["nlp"],
                tenant_id=req.tenant_id,
            )
        )
        return self.run_evaluation(
            EvaluationRunCreateRequest(
                suite_id=suite.suite_id,
                tenant_id=req.tenant_id,
                dataset_version=ds.dataset_version,
                model_version=req.model_version,
                samples=req.samples,
            )
        )

    def compare_runs(
        self,
        baseline_run_id: str | None = None,
        candidate_run_id: str | None = None,
        tenant_id: str | None = None,
    ) -> list[VersionComparisonSchema]:
        if baseline_run_id and candidate_run_id:
            b_run = self.get_run(baseline_run_id, tenant_id=tenant_id)
            c_run = self.get_run(candidate_run_id, tenant_id=tenant_id)
            b_map = {m.metric_name: m.metric_value for m in b_run.metrics}
            c_map = {m.metric_name: m.metric_value for m in c_run.metrics}
            deltas = {
                k: round(c_map[k] - b_map[k], 4)
                for k in sorted(set(b_map) & set(c_map))
            }
            cid = f"CMP-{uuid.uuid4().hex[:10].upper()}"
            rec = ModelComparisonRecord(
                comparison_id=cid,
                tenant_id=b_run.tenant_id,
                baseline_run_id=baseline_run_id,
                candidate_run_id=candidate_run_id,
                deltas_json=deltas,
            )
            self.db.add(rec)
            self.db.commit()
            self.db.refresh(rec)
            return [
                VersionComparisonSchema(
                    comparison_id=cid,
                    baseline_run_id=baseline_run_id,
                    candidate_run_id=candidate_run_id,
                    deltas=deltas,
                    created_at=rec.created_at,
                )
            ]

        stmt = select(ModelComparisonRecord)
        if tenant_id is not None:
            stmt = stmt.where(ModelComparisonRecord.tenant_id == tenant_id)
        rows = self.db.execute(stmt.order_by(ModelComparisonRecord.created_at.desc())).scalars().all()
        return [
            VersionComparisonSchema(
                comparison_id=r.comparison_id,
                baseline_run_id=r.baseline_run_id,
                candidate_run_id=r.candidate_run_id,
                deltas=r.deltas_json,
                created_at=r.created_at,
            )
            for r in rows
        ]

    def get_report(self, report_id: str, tenant_id: str | None = None) -> EvaluationReportSchema:
        rec = self.db.execute(
            select(EvaluationReportRecord).where(EvaluationReportRecord.report_id == report_id)
        ).scalar_one_or_none()
        if rec is None:
            raise EvaluationError("EVALUATION_REPORT_NOT_FOUND", f"Evaluation report '{report_id}' not found.", 404)
        if tenant_id is not None and rec.tenant_id != tenant_id:
            raise EvaluationError("TENANT_ACCESS_DENIED", "Cross-tenant evaluation report access denied.", 403)
        return EvaluationReportSchema.model_validate(rec.report_json)

    def _load_metrics(self, run_id: str) -> list[EvaluationMetricSchema]:
        rows = self.db.execute(
            select(EvaluationMetricRecord).where(EvaluationMetricRecord.run_id == run_id)
        ).scalars().all()
        return [
            EvaluationMetricSchema(
                metric_id=r.metric_id,
                run_id=r.run_id,
                evaluator_name=r.evaluator_name,
                metric_name=r.metric_name,
                metric_value=r.metric_value,
                unit=r.unit,
                metadata=r.metadata_json,
            )
            for r in rows
        ]

    def _find_report_id(self, run_id: str) -> str | None:
        row = self.db.execute(
            select(EvaluationReportRecord.report_id).where(EvaluationReportRecord.run_id == run_id)
        ).scalar_one_or_none()
        return row

    @staticmethod
    def _to_suite_schema(rec: EvaluationSuiteRecord) -> EvaluationSuiteSchema:
        return EvaluationSuiteSchema(
            suite_id=rec.suite_id,
            tenant_id=rec.tenant_id,
            name=rec.name,
            domain=rec.domain,
            description=rec.description,
            evaluator_names=list(rec.evaluator_names_json),
            version=rec.version,
            created_by=rec.created_by,
            created_at=rec.created_at,
        )

    @staticmethod
    def _to_run_schema(
        rec: EvaluationRunRecord,
        metrics: list[EvaluationMetricSchema],
        report_id: str | None = None,
    ) -> EvaluationRunSchema:
        return EvaluationRunSchema(
            run_id=rec.run_id,
            suite_id=rec.suite_id,
            tenant_id=rec.tenant_id,
            dataset_version=rec.dataset_version,
            model_version=rec.model_version,
            agent_versions=dict(rec.agent_versions_json),
            prompt_versions=dict(rec.prompt_versions_json),
            tool_versions=dict(rec.tool_versions_json),
            workflow_version=rec.workflow_version,
            knowledge_snapshot=rec.knowledge_snapshot,
            graph_snapshot=rec.graph_snapshot,
            configuration=dict(rec.configuration_json),
            random_seed=rec.random_seed,
            execution_status=rec.execution_status,
            started_at=rec.started_at,
            completed_at=rec.completed_at,
            report_id=report_id,
            metrics=metrics,
        )
