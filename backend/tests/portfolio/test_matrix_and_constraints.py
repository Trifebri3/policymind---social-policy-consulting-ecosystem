"""Tests for contribution matrix guards, dependency, and mutual exclusion constraints (Sprint 7B)."""

from app.schemas.nlp.portfolio import (
    ContributionCellInput,
    ObjectiveConfig,
    PortfolioConstraintSpec,
)
from app.services.portfolio.contribution_matrix_builder import build_contribution_matrix
from app.services.portfolio.ortools_solver import OrToolsCpSatPortfolioSolver


def test_excludes_missing_cost_and_unvalidated_contributions():
    mat = build_contribution_matrix(
        program_ids=["P1", "P2", "P3"],
        program_names={"P1": "Valid", "P2": "No Cost", "P3": "Unvalidated"},
        program_costs={"P1": 3.0, "P2": None, "P3": 2.0},
        issue_ids=["I1"],
        contributions=[
            ContributionCellInput(program_id="P1", issue_id="I1", contribution_value=0.8, validation_status="verified"),
            ContributionCellInput(program_id="P2", issue_id="I1", contribution_value=0.9, validation_status="verified"),
            ContributionCellInput(program_id="P3", issue_id="I1", contribution_value=0.9, validation_status="unvalidated"),
        ],
        allow_unvalidated_contributions=False,
    )
    assert mat.eligible_program_ids == ["P1"]
    assert mat.excluded_missing_cost == ["P2"]
    assert mat.excluded_missing_contribution == ["P3"]


def test_dependency_and_mutual_exclusion_constraints():
    # P2 depends on P1; P1 and P3 are mutually exclusive
    mat = build_contribution_matrix(
        program_ids=["P1", "P2", "P3"],
        program_names={"P1": "Prereq", "P2": "Dependent", "P3": "Exclusive"},
        program_costs={"P1": 4.0, "P2": 2.0, "P3": 3.0},
        issue_ids=["I1"],
        contributions=[
            ContributionCellInput(program_id="P1", issue_id="I1", contribution_value=0.4, validation_status="verified"),
            ContributionCellInput(program_id="P2", issue_id="I1", contribution_value=0.5, validation_status="verified"),
            ContributionCellInput(program_id="P3", issue_id="I1", contribution_value=0.7, validation_status="verified"),
        ],
    )
    solver = OrToolsCpSatPortfolioSolver()
    sol = solver.solve(
        analysis_id="AN-CON",
        budget=6.0,
        all_program_ids=["P1", "P2", "P3"],
        all_program_costs={"P1": 4.0, "P2": 2.0, "P3": 3.0},
        matrix_data=mat,
        issue_priorities={"I1": 1.0},
        constraints=[
            PortfolioConstraintSpec(
                constraint_id="C-DEP",
                name="P2 requires P1",
                constraint_type="dependency",
                importance="hard",
                program_ids=["P1", "P2"],
            ),
            PortfolioConstraintSpec(
                constraint_id="C-EXC",
                name="P1 and P3 mutually exclusive",
                constraint_type="mutual_exclusion",
                importance="hard",
                program_ids=["P1", "P3"],
            ),
        ],
        objective_config=ObjectiveConfig(),
    )
    assert sol.solver_status == "optimal"
    sel = {p.program_id for p in sol.selected_programs}
    assert sel == {"P1", "P2"}
    assert sol.issue_coverage["I1"] == 0.9
