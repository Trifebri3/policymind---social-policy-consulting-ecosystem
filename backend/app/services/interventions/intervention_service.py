"""Orchestration service for Sprint 6B Intervention Design & Strategy Generation Engine."""

from datetime import datetime, timezone
import time
import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.repositories.intervention_repository import InterventionRepository
from app.schemas.nlp.interventions import (
    CompareInterventionsRequest,
    FeasibilityAssessRequest,
    FeasibilityAssessmentItem,
    InterventionAnalyzeRequest,
    InterventionCandidateSchema,
    InterventionComparisonResponse,
    InterventionGenerateRequest,
    InterventionPointIdentifyRequest,
    InterventionPointSchema,
    InterventionReportSchema,
    InterventionReviewRequest,
    InterventionReviewSchema,
    MonitoringIndicatorCreateRequest,
    MonitoringIndicatorSchema,
    PaginatedInterventionAnalysesResponse,
    RiskAssessRequest,
    RiskItemSchema,
    TheoryOfChangeSchema,
)
from app.services.graph.graph_repository import GraphRepository
from app.services.interventions.comparison_engine import compare_interventions
from app.services.interventions.context_resolver import InterventionError, resolve_intervention_context
from app.services.interventions.dependency_mapper import map_intervention_dependencies
from app.services.interventions.feasibility_assessor import assess_intervention_feasibility
from app.services.interventions.indicator_designer import (
    build_default_mel_indicators,
    create_monitoring_indicator,
)
from app.services.interventions.intervention_generator import (
    INTERVENTION_ALGORITHM_VERSION,
    generate_intervention_candidates,
)
from app.services.interventions.intervention_point_identifier import identify_intervention_points
from app.services.interventions.risk_analyzer import analyze_intervention_risks
from app.services.interventions.theory_of_change_builder import build_theory_of_change


class InterventionService:
    """Coordinates intervention point identification, candidate generation, feasibility, ToC, MEL, and review."""

    def __init__(self, settings: Settings, db: Session, graph_repo: GraphRepository) -> None:
        self.settings = settings
        self.db = db
        self.graph_repo = graph_repo
        self.repo = InterventionRepository(db)

    def analyze(self, req: InterventionAnalyzeRequest) -> InterventionReportSchema:
        t0 = time.perf_counter()
        analysis_id = f"INTAN-{uuid.uuid4().hex[:10].upper()}"

        ctx = resolve_intervention_context(
            db=self.db,
            graph_repo=self.graph_repo,
            issue_id=req.issue_id,
            root_cause_analysis_id=req.root_cause_analysis_id,
            system_thinking_analysis_id=req.system_thinking_analysis_id,
            alignment_analysis_id=req.alignment_analysis_id,
            include_unvalidated_causes=req.include_unvalidated_causes,
        )
        points = identify_intervention_points(analysis_id=analysis_id, ctx=ctx)
        raw_cands = generate_intervention_candidates(
            analysis_id=analysis_id,
            ctx=ctx,
            points=points,
            time_horizons=req.time_horizons,
        )

        enriched_cands: list[InterventionCandidateSchema] = []
        for c in raw_cands:
            fa = assess_intervention_feasibility(c)
            rks = analyze_intervention_risks(c)
            toc = build_theory_of_change(c)
            inds = build_default_mel_indicators(c)
            enriched_cands.append(
                c.model_copy(
                    update={
                        "feasibility_assessments": fa,
                        "risks": rks,
                        "theory_of_change": toc,
                        "indicators": inds,
                    }
                )
            )

        dep_res = map_intervention_dependencies(analysis_id=analysis_id, candidates=enriched_cands)
        exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        config_snap = req.model_dump(mode="json")

        report = InterventionReportSchema(
            analysis_id=analysis_id,
            version_number=1,
            analysis_context={
                "geographic_scope": req.geographic_scope,
                "time_horizons": req.time_horizons,
                "root_cause_analysis_id": req.root_cause_analysis_id,
                "system_thinking_analysis_id": req.system_thinking_analysis_id,
                "alignment_analysis_id": req.alignment_analysis_id,
            },
            target_issue={"issue_id": ctx.issue_id, "issue_name": ctx.issue_name},
            intervention_points=points,
            candidates=enriched_cands,
            dependencies=dep_res.dependencies,
            dependency_warnings=dep_res.warnings,
            assumptions=[
                "Generated intervention proposals are unvalidated decision-support alternatives, not policy mandates.",
                "Cost estimates marked not_estimated require local budgeting before portfolio optimization.",
            ],
            limitations=[
                "Theory of Change causal links represent hypothesized pathways pending empirical MEL verification.",
                "Does not perform quantitative impact prediction or budget-constrained portfolio optimization.",
            ],
            algorithm_version=INTERVENTION_ALGORITHM_VERSION,
            configuration_snapshot=config_snap,
            execution_ms=exec_ms,
            created_at=datetime.now(timezone.utc),
        )

        self.repo.save_analysis_bundle(
            analysis_id=analysis_id,
            issue_id=ctx.issue_id,
            root_cause_analysis_id=req.root_cause_analysis_id,
            system_thinking_analysis_id=req.system_thinking_analysis_id,
            alignment_analysis_id=req.alignment_analysis_id,
            algorithm_version=INTERVENTION_ALGORITHM_VERSION,
            configuration_snapshot=config_snap,
            provenance={"points": len(points), "candidates": len(enriched_cands)},
            created_by=req.created_by,
            points=points,
            candidates=enriched_cands,
            dependencies=dep_res.dependencies,
            report=report,
        )
        return report

    def identify_points_adhoc(self, req: InterventionPointIdentifyRequest) -> list[InterventionPointSchema]:
        ctx = resolve_intervention_context(
            db=self.db,
            graph_repo=self.graph_repo,
            issue_id=req.issue_id,
            root_cause_analysis_id=req.root_cause_analysis_id,
            system_thinking_analysis_id=req.system_thinking_analysis_id,
            alignment_analysis_id=req.alignment_analysis_id,
            include_unvalidated_causes=req.include_unvalidated_causes,
        )
        return identify_intervention_points(analysis_id="ADHOC", ctx=ctx)

    def generate_for_analysis(self, req: InterventionGenerateRequest) -> list[InterventionCandidateSchema]:
        rec = self.repo.get_analysis(req.analysis_id)
        if rec is None:
            raise InterventionError("ANALYSIS_NOT_FOUND", f"Intervention analysis '{req.analysis_id}' not found.", 404)
        ctx = resolve_intervention_context(
            db=self.db,
            graph_repo=self.graph_repo,
            issue_id=rec.issue_id,
            root_cause_analysis_id=rec.root_cause_analysis_id,
            system_thinking_analysis_id=rec.system_thinking_analysis_id,
            alignment_analysis_id=rec.alignment_analysis_id,
        )
        points = self.repo.list_points(req.analysis_id)
        return generate_intervention_candidates(
            analysis_id=req.analysis_id,
            ctx=ctx,
            points=points,
            time_horizons=req.time_horizons,
        )

    def list_analyses(self, page: int = 1, page_size: int = 20) -> PaginatedInterventionAnalysesResponse:
        items, total = self.repo.list_analyses(page=page, page_size=page_size)
        return PaginatedInterventionAnalysesResponse(items=items, total=total, page=page, page_size=page_size)

    def get_report(self, analysis_id: str) -> InterventionReportSchema:
        rec = self.repo.get_analysis(analysis_id)
        if rec is None:
            raise InterventionError("ANALYSIS_NOT_FOUND", f"Intervention analysis '{analysis_id}' not found.", 404)
        return InterventionReportSchema.model_validate(rec.report_json)

    def list_points(self, analysis_id: str) -> list[InterventionPointSchema]:
        if self.repo.get_analysis(analysis_id) is None:
            raise InterventionError("ANALYSIS_NOT_FOUND", f"Intervention analysis '{analysis_id}' not found.", 404)
        return self.repo.list_points(analysis_id)

    def list_candidates(self, analysis_id: str) -> list[InterventionCandidateSchema]:
        if self.repo.get_analysis(analysis_id) is None:
            raise InterventionError("ANALYSIS_NOT_FOUND", f"Intervention analysis '{analysis_id}' not found.", 404)
        return self.repo.list_candidates(analysis_id)

    def get_candidate(self, intervention_id: str) -> InterventionCandidateSchema:
        cand = self.repo.get_candidate(intervention_id)
        if cand is None:
            raise InterventionError("INTERVENTION_NOT_FOUND", f"Intervention '{intervention_id}' not found.", 404)
        return cand

    def assess_feasibility(
        self, intervention_id: str, req: FeasibilityAssessRequest
    ) -> list[FeasibilityAssessmentItem]:
        cand = self.get_candidate(intervention_id)
        items = assess_intervention_feasibility(cand, req)
        self.repo.save_feasibility(intervention_id, items)
        return items

    def assess_risks(self, intervention_id: str, req: RiskAssessRequest) -> list[RiskItemSchema]:
        cand = self.get_candidate(intervention_id)
        risks = analyze_intervention_risks(cand, req)
        self.repo.save_risks(intervention_id, risks)
        return risks

    def build_toc(self, intervention_id: str) -> TheoryOfChangeSchema:
        cand = self.get_candidate(intervention_id)
        toc = build_theory_of_change(cand)
        return self.repo.save_theory_of_change(intervention_id, toc)

    def get_toc(self, intervention_id: str) -> TheoryOfChangeSchema:
        cand = self.get_candidate(intervention_id)
        if cand.theory_of_change is None:
            raise InterventionError("TOC_NOT_FOUND", f"No Theory of Change found for '{intervention_id}'.", 404)
        return cand.theory_of_change

    def add_indicator(
        self, intervention_id: str, req: MonitoringIndicatorCreateRequest
    ) -> MonitoringIndicatorSchema:
        self.get_candidate(intervention_id)
        ind = create_monitoring_indicator(intervention_id, req)
        self.repo.add_indicator(intervention_id, ind)
        return ind

    def compare(self, req: CompareInterventionsRequest) -> InterventionComparisonResponse:
        cands = [self.get_candidate(cid) for cid in req.candidate_ids]
        res = compare_interventions(
            analysis_id=req.analysis_id,
            candidates=cands,
            weights=req.weights,
            ranked=req.ranked,
        )
        self.repo.save_comparison(
            comparison_id=res.comparison_id,
            analysis_id=req.analysis_id,
            candidate_ids=req.candidate_ids,
            weights=res.weights_used,
            result=res.model_dump(mode="json"),
            created_by=req.created_by,
        )
        return res

    def review_candidate(
        self, intervention_id: str, req: InterventionReviewRequest
    ) -> InterventionReviewSchema:
        if self.settings.app_env == "production":
            raise InterventionError(
                "AUTHORIZATION_REQUIRED",
                "Intervention review requires authenticated authorization in production.",
                403,
            )
        res = self.repo.review_candidate(intervention_id, req)
        if res is None:
            raise InterventionError("INTERVENTION_NOT_FOUND", f"Intervention '{intervention_id}' not found.", 404)
        return res
