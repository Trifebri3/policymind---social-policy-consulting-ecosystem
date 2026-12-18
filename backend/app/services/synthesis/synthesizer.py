"""Decision Synthesizer assembling 15 structured sections, findings, alternatives, and recommendations."""

from datetime import datetime, timezone
import uuid

from sqlalchemy.orm import Session

from app.repositories.alignment_repository import AlignmentRepository
from app.repositories.intervention_repository import InterventionRepository
from app.repositories.portfolio_repository import PortfolioRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.root_cause_repository import RootCauseRepository
from app.repositories.system_thinking_repository import SystemThinkingRepository
from app.schemas.nlp.orchestration import OrchestrationState
from app.schemas.nlp.synthesis import (
    ConsistencyAssessmentItem,
    ContradictionItem,
    DecisionAlternativeSchema,
    DecisionFindingSchema,
    DecisionSynthesisSchema,
    EvidenceBundleItem,
    EvidenceCoverageProfile,
    RecommendationSchema,
    SynthesisSectionSchema,
    UncertaintyItem,
)

SYNTHESIS_ALGORITHM_VERSION = "synth-8b-v1.0"


def synthesize_decision(
    *,
    db: Session,
    state: OrchestrationState,
    evidence_bundle: list[EvidenceBundleItem],
    consistency_checks: list[ConsistencyAssessmentItem],
    contradictions: list[ContradictionItem],
    uncertainties: list[UncertaintyItem],
    evidence_coverage: EvidenceCoverageProfile,
) -> DecisionSynthesisSchema:
    """Synthesize all available upstream engine outputs into structured decision intelligence."""
    synthesis_id = f"SYN-{uuid.uuid4().hex[:10].upper()}"
    findings: list[DecisionFindingSchema] = []
    alternatives: list[DecisionAlternativeSchema] = []
    recommendations: list[RecommendationSchema] = []

    rca_cands = (
        RootCauseRepository(db).list_candidates(state.root_cause_analysis_id, page=1, page_size=20).items
        if state.root_cause_analysis_id
        else []
    )
    st_vars, _ = (
        SystemThinkingRepository(db).list_variables(state.system_thinking_analysis_id, page=1, page_size=30)
        if state.system_thinking_analysis_id
        else ([], 0)
    )
    st_loops, _ = (
        SystemThinkingRepository(db).list_loops(state.system_thinking_analysis_id, page=1, page_size=20)
        if state.system_thinking_analysis_id
        else ([], 0)
    )
    sdg_alns = (
        AlignmentRepository(db).list_candidates(state.alignment_analysis_id, layer="sdg")
        if state.alignment_analysis_id
        else []
    )
    pol_alns = (
        AlignmentRepository(db).list_candidates(state.alignment_analysis_id, layer="policy")
        if state.alignment_analysis_id
        else []
    )
    pol_gaps = (
        AlignmentRepository(db).list_gaps(state.alignment_analysis_id)
        if state.alignment_analysis_id
        else []
    )
    pol_confs = (
        AlignmentRepository(db).list_conflicts(state.alignment_analysis_id)
        if state.alignment_analysis_id
        else []
    )
    interventions = (
        InterventionRepository(db).list_candidates(state.intervention_analysis_id)
        if state.intervention_analysis_id
        else []
    )
    prog_matches = (
        ProgramRepository(db).list_match_candidates(state.program_match_analysis_id)
        if state.program_match_analysis_id
        else []
    )
    port_rec = (
        PortfolioRepository(db).get_analysis(state.portfolio_analysis_id)
        if state.portfolio_analysis_id
        else None
    )

    for c in rca_cands[:5]:
        findings.append(
            DecisionFindingSchema(
                finding_id=f"DFND-{uuid.uuid4().hex[:8].upper()}",
                title=f"Root-Cause Candidate: {c.factor_name}",
                description=c.classification_rationale,
                category="root_cause",
                related_issue_ids=[state.issue_id] if state.issue_id else [],
                evidence_references=[e.evidence_id for e in c.evidence_links],
                assumptions=c.limitations,
                validation_status=c.validation_status,
                source_provenance=[state.root_cause_analysis_id or ""],
            )
        )

    for g in pol_gaps[:5]:
        findings.append(
            DecisionFindingSchema(
                finding_id=f"DFND-{uuid.uuid4().hex[:8].upper()}",
                title=f"Policy Gap: {g.gap_type}",
                description=g.description,
                category="policy_gap",
                related_issue_ids=g.related_issue_ids,
                evidence_references=g.evidence_ids,
                assumptions=g.limitations,
                validation_status="unvalidated",
                source_provenance=[state.alignment_analysis_id or ""],
            )
        )

    matched_prog_ids = [m.program_id for m in prog_matches]
    for ic in interventions[:5]:
        alt_id = f"DALT-{uuid.uuid4().hex[:8].upper()}"
        fa_status = ic.feasibility_assessments[0].status if ic.feasibility_assessments else "not_assessed"
        alternatives.append(
            DecisionAlternativeSchema(
                alternative_id=alt_id,
                title=ic.name,
                description=ic.description,
                target_issue=state.problem_statement,
                target_root_causes=ic.target_cause_ids,
                intervention_references=[ic.intervention_id],
                program_references=matched_prog_ids,
                expected_outputs=ic.expected_outputs,
                expected_outcomes=ic.expected_outcomes,
                risks=[r.description for r in ic.risks[:3]],
                trade_offs=["Resource allocation and implementation readiness require local verification."],
                evidence_references=ic.evidence_ids,
                assumptions=ic.assumptions,
                feasibility_status=fa_status,
            )
        )
        recommendations.append(
            RecommendationSchema(
                recommendation_id=f"DREC-{uuid.uuid4().hex[:8].upper()}",
                title=f"Consider {ic.name} ({ic.time_horizon})",
                alternative_id=alt_id,
                rationale=f"Addresses upstream root cause(s) under {ic.time_horizon} horizon.",
                supporting_evidence=ic.evidence_ids,
                missing_information=["Verified local budget and baseline MEL indicators"] if not ic.evidence_ids else [],
                applicable_constraints=[f"Budget cap: {port_rec.budget}"] if port_rec else [],
                trade_offs=["Requires institutional coordination and stakeholder validation."],
                requires_human_approval=True,
                validation_status="unvalidated",
            )
        )

    is_partial = not all(
        [
            state.root_cause_analysis_id,
            state.system_thinking_analysis_id,
            state.alignment_analysis_id,
            state.intervention_analysis_id,
        ]
    )

    exec_summary = (
        f"Decision synthesis for '{state.problem_statement}' "
        f"({len(findings)} findings, {len(alternatives)} alternatives, "
        f"{len(contradictions)} contradictions, {len(uncertainties)} uncertainties). "
        f"All unvalidated outputs require human review."
    )

    port_sol = port_rec.report_json.get("solution", {}) if port_rec else {}

    def _sec(num: int, key: str, title: str, content: str, present: bool, refs: list[str]) -> SynthesisSectionSchema:
        return SynthesisSectionSchema(
            section_number=num,
            section_key=key,
            title=title,
            completeness="complete" if present else "missing_upstream_data",
            content=content if present else f"Upstream data for '{title}' was not available in this run.",
            source_references=[r for r in refs if r],
        )

    sections = [
        _sec(1, "executive_summary", "Executive Summary", exec_summary, True, [state.run_id]),
        _sec(2, "problem_landscape", "Problem Landscape", f"Problem: {state.problem_statement} (Issue: {state.issue_id or 'unresolved'})", True, [state.issue_id or ""]),
        _sec(3, "evidence_overview", "Evidence Overview", f"Aggregated {len(evidence_bundle)} evidence item(s) ({evidence_coverage.total_non_synthetic_citations} non-synthetic).", bool(evidence_bundle), [e.evidence_id for e in evidence_bundle[:5]]),
        _sec(4, "root_cause_findings", "Root Cause Findings", f"Identified {len(rca_cands)} candidate factor(s).", bool(state.root_cause_analysis_id), [state.root_cause_analysis_id or ""]),
        _sec(5, "system_thinking_findings", "System Thinking Findings", f"Mapped {len(st_vars)} system variable(s) and {len(st_loops)} feedback loop(s).", bool(state.system_thinking_analysis_id), [state.system_thinking_analysis_id or ""]),
        _sec(6, "sdg_alignment", "SDG Alignment", f"Evaluated {len(sdg_alns)} SDG target alignment(s).", bool(sdg_alns), [state.alignment_analysis_id or ""]),
        _sec(7, "policy_alignment", "National and Local Policy Alignment", f"Evaluated {len(pol_alns)} policy provision alignment(s).", bool(pol_alns), [state.alignment_analysis_id or ""]),
        _sec(8, "policy_gaps_and_conflicts", "Policy Gaps and Conflicts", f"Detected {len(pol_gaps)} gap(s) and {len(pol_confs)} conflict/overlap candidate(s).", bool(state.alignment_analysis_id), [state.alignment_analysis_id or ""]),
        _sec(9, "intervention_alternatives", "Intervention Alternatives", f"Generated {len(interventions)} intervention alternative(s).", bool(interventions), [state.intervention_analysis_id or ""]),
        _sec(10, "program_matching", "Program Matching", f"Matched {len(prog_matches)} program(s) from Program Registry.", bool(prog_matches), [state.program_match_analysis_id or ""]),
        _sec(11, "portfolio_optimization", "Portfolio Optimization", f"Solver status: {port_sol.get('solver_status', 'not_run')}, selected: {len(port_sol.get('selected_programs', []))}.", bool(port_rec), [state.portfolio_analysis_id or ""]),
        _sec(12, "risk_and_tradeoffs", "Risk and Trade-offs", f"Tracked {len(contradictions)} contradiction(s) and {len(uncertainties)} uncertainty item(s).", True, []),
        _sec(13, "implementation_roadmap", "Implementation Roadmap", f"Alternatives span short-, medium-, and long-term horizons ({len(alternatives)} options).", bool(alternatives), [state.intervention_analysis_id or ""]),
        _sec(14, "monitoring_indicators", "Monitoring Indicators", "MEL indicators attached to intervention alternatives require baseline verification.", bool(interventions), [state.intervention_analysis_id or ""]),
        _sec(15, "assumptions_and_limitations", "Assumptions and Limitations", "All candidate findings, causal links, and solver selections require expert validation.", True, []),
    ]

    return DecisionSynthesisSchema(
        synthesis_id=synthesis_id,
        workflow_run_id=state.run_id,
        tenant_id=state.tenant_id,
        project_id=state.project_id,
        is_partial=is_partial,
        executive_summary=exec_summary,
        sections=sections,
        findings=findings,
        evidence_bundle=evidence_bundle,
        consistency_checks=consistency_checks,
        contradictions=contradictions,
        uncertainties=uncertainties,
        evidence_coverage=evidence_coverage,
        alternatives=alternatives,
        recommendations=recommendations,
        algorithm_version=SYNTHESIS_ALGORITHM_VERSION,
        created_at=datetime.now(timezone.utc),
    )
