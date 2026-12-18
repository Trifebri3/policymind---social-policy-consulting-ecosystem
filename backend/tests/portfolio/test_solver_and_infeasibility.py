"""Tests comparing CP-SAT against brute-force enumeration and testing infeasibility diagnosis (Sprint 7B)."""

from app.schemas.nlp.portfolio import (
    ContributionCellInput,
    ObjectiveConfig,
    PortfolioConstraintSpec,
)
from app.services.portfolio.contribution_matrix_builder import build_contribution_matrix
from app.services.portfolio.evaluation import brute_force_max_coverage
from app.services.portfolio.ortools_solver import OrToolsCpSatPortfolioSolver


def test_cpsat_matches_brute_force_on_four_program_five_issue_model():
    # Illustrative 4-program 5-issue model with budget = 9
    progs = ["A", "B", "C", "D"]
    costs = {"A": 4.0, "B": 3.0, "C": 3.0, "D": 3.0}
    issues = {"flood": 1.0, "poverty": 1.0, "food": 1.0, "youth": 1.0, "env": 1.0}
    raw_matrix = {
        "A": {"flood": 0.9, "poverty": 0.1, "food": 0.3, "youth": 0.1, "env": 0.5},
        "B": {"flood": 0.2, "poverty": 0.6, "food": 0.9, "youth": 0.4, "env": 0.9},
        "C": {"flood": 0.1, "poverty": 0.7, "food": 0.2, "youth": 0.9, "env": 0.2},
        "D": {"flood": 0.3, "poverty": 0.2, "food": 0.1, "youth": 0.3, "env": 0.9},
    }
    cells = [
        ContributionCellInput(program_id=p, issue_id=i, contribution_value=val, validation_status="verified")
        for p, imap in raw_matrix.items()
        for i, val in imap.items()
    ]
    mat = build_contribution_matrix(
        program_ids=progs,
        program_names={p: f"Program {p}" for p in progs},
        program_costs=costs,
        issue_ids=list(issues.keys()),
        contributions=cells,
    )

    bf_obj, bf_combo = brute_force_max_coverage(
        program_ids=progs,
        costs=costs,
        budget=9.0,
        issue_priorities=issues,
        matrix=raw_matrix,
    )

    sol = OrToolsCpSatPortfolioSolver().solve(
        analysis_id="AN-BF",
        budget=9.0,
        all_program_ids=progs,
        all_program_costs=costs,
        matrix_data=mat,
        issue_priorities=issues,
        constraints=[],
        objective_config=ObjectiveConfig(),
    )
    assert sol.solver_status == "optimal"
    assert sol.objective_value == bf_obj
    assert sorted(p.program_id for p in sol.selected_programs) == sorted(bf_combo)
    assert sol.total_cost <= 9.0
    # Verify double-counting cap: no issue exceeds 1.0
    assert all(0.0 <= cov <= 1.0 for cov in sol.issue_coverage.values())


def test_infeasibility_diagnosis_reports_conflicting_constraints():
    mat = build_contribution_matrix(
        program_ids=["P1"],
        program_names={"P1": "Program 1"},
        program_costs={"P1": 10.0},
        issue_ids=["I1"],
        contributions=[
            ContributionCellInput(program_id="P1", issue_id="I1", contribution_value=0.8, validation_status="verified")
        ],
    )
    sol = OrToolsCpSatPortfolioSolver().solve(
        analysis_id="AN-INF",
        budget=5.0,  # Too small for P1 (cost 10)
        all_program_ids=["P1"],
        all_program_costs={"P1": 10.0},
        matrix_data=mat,
        issue_priorities={"I1": 1.0},
        constraints=[
            PortfolioConstraintSpec(
                constraint_id="C-MIN",
                name="Require 50% coverage on I1",
                constraint_type="min_issue_coverage",
                importance="hard",
                issue_id="I1",
                target_value=0.5,
            )
        ],
        objective_config=ObjectiveConfig(),
    )
    assert sol.solver_status == "infeasible"
    assert sol.diagnostics.is_infeasible is True
    assert sol.diagnostics.is_timeout is False
    assert set(sol.diagnostics.conflicting_constraint_ids) >= {"HARD_BUDGET", "C-MIN"}
