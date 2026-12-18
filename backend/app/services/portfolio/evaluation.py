"""Exact brute-force enumeration helper for verifying CP-SAT solutions on small models."""

from itertools import product


def brute_force_max_coverage(
    *,
    program_ids: list[str],
    costs: dict[str, float],
    budget: float,
    issue_priorities: dict[str, float],
    matrix: dict[str, dict[str, float]],
) -> tuple[float, list[str]]:
    """Enumerate all 2^m binary combinations to find exact maximum weighted capped coverage."""
    best_obj = -1.0
    best_combo: list[str] = []

    for bits in product([0, 1], repeat=len(program_ids)):
        selected = [pid for pid, b in zip(program_ids, bits) if b == 1]
        total_cost = sum(costs[pid] for pid in selected)
        if total_cost > budget + 1e-9:
            continue
        obj = 0.0
        for iid, weight in issue_priorities.items():
            cov = min(1.0, sum(matrix.get(pid, {}).get(iid, 0.0) for pid in selected))
            obj += weight * cov
        if obj > best_obj + 1e-9:
            best_obj = obj
            best_combo = selected

    return round(best_obj, 4), best_combo
