"""Program–Issue Contribution Matrix builder with strict missing/unvalidated data guards."""

from dataclasses import dataclass, field

from app.schemas.nlp.portfolio import ContributionCellInput


@dataclass
class EligibleMatrixData:
    eligible_program_ids: list[str]
    program_names: dict[str, str]
    program_costs: dict[str, float]
    matrix: dict[str, dict[str, float]]  # program_id -> {issue_id: contribution_value}
    excluded_missing_cost: list[str] = field(default_factory=list)
    excluded_missing_contribution: list[str] = field(default_factory=list)
    excluded_reasons: dict[str, str] = field(default_factory=dict)


def build_contribution_matrix(
    *,
    program_ids: list[str],
    program_names: dict[str, str],
    program_costs: dict[str, float | None],
    issue_ids: list[str],
    contributions: list[ContributionCellInput],
    allow_unvalidated_contributions: bool = False,
) -> EligibleMatrixData:
    """Build validated contribution matrix without fabricating missing costs or contributions."""
    cells_by_prog: dict[str, dict[str, ContributionCellInput]] = {}
    for c in contributions:
        cells_by_prog.setdefault(c.program_id, {})[c.issue_id] = c

    eligible: list[str] = []
    valid_costs: dict[str, float] = {}
    matrix: dict[str, dict[str, float]] = {}
    missing_cost: list[str] = []
    missing_contrib: list[str] = []
    reasons: dict[str, str] = {}

    issue_set = set(issue_ids)
    for pid in program_ids:
        cost = program_costs.get(pid)
        if cost is None:
            missing_cost.append(pid)
            reasons[pid] = "Excluded from quantitative optimization: program cost is unavailable (not fabricated)."
            continue

        prog_cells = cells_by_prog.get(pid, {})
        valid_cells: dict[str, float] = {}
        for iid in issue_set:
            cell = prog_cells.get(iid)
            if cell is None or cell.contribution_value is None:
                continue
            if not allow_unvalidated_contributions and cell.validation_status == "unvalidated":
                continue
            valid_cells[iid] = cell.contribution_value

        if not valid_cells:
            missing_contrib.append(pid)
            reasons[pid] = (
                "Excluded from quantitative optimization: no eligible verified/approved contribution values."
            )
            continue

        eligible.append(pid)
        valid_costs[pid] = float(cost)
        matrix[pid] = valid_cells

    return EligibleMatrixData(
        eligible_program_ids=eligible,
        program_names=program_names,
        program_costs=valid_costs,
        matrix=matrix,
        excluded_missing_cost=missing_cost,
        excluded_missing_contribution=missing_contrib,
        excluded_reasons=reasons,
    )
