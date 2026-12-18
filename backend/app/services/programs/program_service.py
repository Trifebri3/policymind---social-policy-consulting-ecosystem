"""Orchestration service for Sprint 7A Program Registry & Program Matching Engine."""

from datetime import datetime, timezone
import time
import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.repositories.intervention_repository import InterventionRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.root_cause_repository import RootCauseRepository
from app.schemas.nlp.programs import (
    PaginatedProgramMatchAnalysesResponse,
    PaginatedProgramsResponse,
    ProgramCompareRequest,
    ProgramComparisonResponse,
    ProgramCoverageGapSchema,
    ProgramCreateRequest,
    ProgramImportRequest,
    ProgramImportResponse,
    ProgramIntelligenceReportSchema,
    ProgramMatchAnalyzeRequest,
    ProgramMatchCandidateSchema,
    ProgramOverlapSchema,
    ProgramReviewRequest,
    ProgramReviewSchema,
    ProgramSchema,
    ProgramUpdateRequest,
)
from app.services.graph.graph_repository import GraphRepository
from app.services.programs.comparison_engine import compare_matched_programs
from app.services.programs.coverage_analyzer import analyze_program_coverage
from app.services.programs.matching_engine import (
    PROGRAM_MATCH_ALGORITHM_VERSION,
    evaluate_program_match,
)
from app.services.programs.overlap_detector import detect_program_overlaps_and_complementarity
from app.services.programs.program_ingestion import (
    extract_program_from_text,
    import_programs,
    register_program,
)
from app.services.programs.program_normalizer import PROGRAM_CATEGORIES
from app.services.root_cause.issue_resolver import resolve_target_issue


class ProgramError(Exception):
    """Structured error raised by Sprint 7A Program services."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


class ProgramService:
    """Coordinates Program Registry CRUD/ingestion and Program Matching workflows."""

    def __init__(self, settings: Settings, db: Session, graph_repo: GraphRepository) -> None:
        self.settings = settings
        self.db = db
        self.graph_repo = graph_repo
        self.repo = ProgramRepository(db)

    def _check_review_auth(self) -> None:
        if self.settings.app_env == "production":
            raise ProgramError(
                "AUTHORIZATION_REQUIRED",
                "Program review actions require authenticated authorization in production.",
                403,
            )

    def create_program(self, req: ProgramCreateRequest) -> ProgramSchema:
        return register_program(self.db, req)

    def list_programs(
        self,
        *,
        program_type: str | None = None,
        program_status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedProgramsResponse:
        rows, total = self.repo.list_programs(
            program_type=program_type,
            program_status=program_status,
            page=page,
            page_size=page_size,
        )
        return PaginatedProgramsResponse(
            items=[self.repo.to_schema(r) for r in rows],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_program(self, program_id: str) -> ProgramSchema:
        rec = self.repo.get_program(program_id)
        if rec is None:
            raise ProgramError("PROGRAM_NOT_FOUND", f"Program '{program_id}' not found.", 404)
        return self.repo.to_schema(rec)

    def update_program(self, program_id: str, req: ProgramUpdateRequest) -> ProgramSchema:
        res = self.repo.update_program(program_id, req)
        if res is None:
            raise ProgramError("PROGRAM_NOT_FOUND", f"Program '{program_id}' not found.", 404)
        return res

    def import_batch(self, req: ProgramImportRequest) -> ProgramImportResponse:
        return import_programs(self.db, req)

    def extract_program(self, program_id: str) -> ProgramSchema:
        res = extract_program_from_text(self.db, program_id)
        if res is None:
            raise ProgramError("PROGRAM_NOT_FOUND", f"Program '{program_id}' not found.", 404)
        return res

    def review_program(self, program_id: str, req: ProgramReviewRequest) -> ProgramReviewSchema:
        self._check_review_auth()
        res = self.repo.review_program(program_id, req)
        if res is None:
            raise ProgramError("PROGRAM_NOT_FOUND", f"Program '{program_id}' not found.", 404)
        return res

    def list_categories(self) -> list[dict[str, str]]:
        return PROGRAM_CATEGORIES

    def analyze_matching(self, req: ProgramMatchAnalyzeRequest) -> ProgramIntelligenceReportSchema:
        t0 = time.perf_counter()
        analysis_id = f"PMAT-{uuid.uuid4().hex[:10].upper()}"

        issue_id = req.issue_id
        issue_terms: list[str] = []
        cause_ids: list[str] = []
        cause_terms: list[str] = []
        intervention_ids: list[str] = []
        intervention_terms: list[str] = []

        if req.root_cause_analysis_id:
            rca_repo = RootCauseRepository(self.db)
            rca = rca_repo.get_analysis(req.root_cause_analysis_id)
            if rca is None:
                raise ProgramError("RCA_NOT_FOUND", f"Root Cause Analysis '{req.root_cause_analysis_id}' not found.", 404)
            issue_id = issue_id or rca.issue_id
            issue_terms.append(rca.resolved_issue_name)
            for c in rca_repo.list_candidates(req.root_cause_analysis_id, page=1, page_size=50).items:
                cause_ids.append(c.entity_id)
                cause_terms.append(c.factor_name)

        if req.intervention_analysis_id:
            int_repo = InterventionRepository(self.db)
            ian = int_repo.get_analysis(req.intervention_analysis_id)
            if ian is None:
                raise ProgramError("INTERVENTION_ANALYSIS_NOT_FOUND", f"Intervention analysis '{req.intervention_analysis_id}' not found.", 404)
            issue_id = issue_id or ian.issue_id
            for ic in int_repo.list_candidates(req.intervention_analysis_id):
                intervention_ids.append(ic.intervention_id)
                intervention_terms.append(ic.name)

        if issue_id:
            outcome = resolve_target_issue(self.graph_repo, issue_id=issue_id)
            if outcome.resolved_node is not None:
                issue_terms.append(outcome.resolved_node.canonical_name)

        all_programs, total_programs = self.repo.list_programs(page=1, page_size=500)
        matches: list[ProgramMatchCandidateSchema] = []
        matched_records = []
        for prog in all_programs:
            cand = evaluate_program_match(
                analysis_id=analysis_id,
                program=prog,
                req=req,
                issue_terms=issue_terms,
                cause_ids=cause_ids,
                cause_terms=cause_terms,
                intervention_ids=intervention_ids,
                intervention_terms=intervention_terms,
            )
            if cand is not None:
                matches.append(cand)
                matched_records.append(prog)

        matches.sort(key=lambda m: (-(m.composite_score or 0.0), m.program_name.lower()))
        gaps = analyze_program_coverage(
            req=req,
            matches=matches,
            cause_names=cause_terms,
            intervention_names=intervention_terms,
        )
        overlaps = detect_program_overlaps_and_complementarity(matched_records)

        exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        config_snap = req.model_dump(mode="json")
        report = ProgramIntelligenceReportSchema(
            analysis_id=analysis_id,
            analysis_context={
                "issue_id": issue_id,
                "location": req.location,
                "target_population": req.target_population,
                "root_cause_analysis_id": req.root_cause_analysis_id,
                "intervention_analysis_id": req.intervention_analysis_id,
            },
            registry_scope={
                "total_registered_programs_searched": total_programs,
                "include_inactive_programs": req.include_inactive_programs,
            },
            matches=matches,
            coverage_gaps=gaps,
            overlaps=overlaps,
            limitations=[
                "Matching scores are heuristic indicators over known dimensions and do not predict program success.",
                "Coverage status 'no_match_found' reflects only the current Program Registry contents.",
            ],
            algorithm_version=PROGRAM_MATCH_ALGORITHM_VERSION,
            configuration_snapshot=config_snap,
            execution_ms=exec_ms,
            created_at=datetime.now(timezone.utc),
        )

        self.repo.save_match_bundle(
            analysis_id=analysis_id,
            issue_id=issue_id,
            root_cause_analysis_id=req.root_cause_analysis_id,
            intervention_analysis_id=req.intervention_analysis_id,
            algorithm_version=PROGRAM_MATCH_ALGORITHM_VERSION,
            configuration_snapshot=config_snap,
            created_by=req.created_by,
            matches=matches,
            gaps=gaps,
            overlaps=overlaps,
            report=report,
        )
        return report

    def list_match_analyses(self, page: int = 1, page_size: int = 20) -> PaginatedProgramMatchAnalysesResponse:
        items, total = self.repo.list_match_analyses(page=page, page_size=page_size)
        return PaginatedProgramMatchAnalysesResponse(items=items, total=total, page=page, page_size=page_size)

    def get_match_report(self, analysis_id: str) -> ProgramIntelligenceReportSchema:
        rec = self.repo.get_match_analysis(analysis_id)
        if rec is None:
            raise ProgramError("ANALYSIS_NOT_FOUND", f"Program matching analysis '{analysis_id}' not found.", 404)
        return ProgramIntelligenceReportSchema.model_validate(rec.report_json)

    def list_matches(self, analysis_id: str) -> list[ProgramMatchCandidateSchema]:
        if self.repo.get_match_analysis(analysis_id) is None:
            raise ProgramError("ANALYSIS_NOT_FOUND", f"Program matching analysis '{analysis_id}' not found.", 404)
        return self.repo.list_match_candidates(analysis_id)

    def list_gaps(self, analysis_id: str) -> list[ProgramCoverageGapSchema]:
        if self.repo.get_match_analysis(analysis_id) is None:
            raise ProgramError("ANALYSIS_NOT_FOUND", f"Program matching analysis '{analysis_id}' not found.", 404)
        return self.repo.list_coverage_gaps(analysis_id)

    def list_overlaps(self, analysis_id: str) -> list[ProgramOverlapSchema]:
        if self.repo.get_match_analysis(analysis_id) is None:
            raise ProgramError("ANALYSIS_NOT_FOUND", f"Program matching analysis '{analysis_id}' not found.", 404)
        return self.repo.list_overlaps(analysis_id)

    def compare_programs(self, req: ProgramCompareRequest) -> ProgramComparisonResponse:
        cands = self.list_matches(req.analysis_id)
        return compare_matched_programs(req=req, candidates=cands)

    def review_match_candidate(self, candidate_id: str, req: ProgramReviewRequest) -> ProgramReviewSchema:
        self._check_review_auth()
        res = self.repo.review_match_candidate(candidate_id, req)
        if res is None:
            raise ProgramError("CANDIDATE_NOT_FOUND", f"Match candidate '{candidate_id}' not found.", 404)
        return res
