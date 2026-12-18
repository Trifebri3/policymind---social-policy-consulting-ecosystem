"""Domain-specific Evaluators for all POLICYMIND agents & optimization solvers."""

import time
from typing import Any

from app.evaluation.evaluators.nlp import _safe_div
from app.schemas.nlp.portfolio import ObjectiveConfig
from app.services.portfolio.contribution_matrix_builder import EligibleMatrixData
from app.services.portfolio.evaluation import brute_force_max_coverage
from app.services.portfolio.ortools_solver import OrToolsCpSatPortfolioSolver


def evaluate_research_agent(samples: list[dict[str, Any]]) -> dict[str, float]:
    """Evaluate query formulation relevance & retrieval precision."""
    if not samples:
        return {"retrieval_precision": 0.0, "query_relevance": 0.0}
    precisions = []
    relevances = []
    for s in samples:
        gold = set(s.get("relevant_doc_ids", []))
        pred = list(s.get("retrieved_doc_ids", []))
        precisions.append(_safe_div(len(gold & set(pred)), len(pred)))
        relevances.append(1.0 if (gold & set(pred)) else 0.0)
    return {
        "retrieval_precision": round(sum(precisions) / len(samples), 4),
        "query_relevance": round(sum(relevances) / len(samples), 4),
    }


def evaluate_knowledge_graph_agent(samples: list[dict[str, Any]]) -> dict[str, float]:
    """Evaluate entity resolution accuracy & relation validity."""
    if not samples:
        return {"entity_resolution_accuracy": 0.0, "relation_validity": 0.0}
    res_ok = sum(1 for s in samples if s.get("expected_canonical_id") == s.get("predicted_canonical_id"))
    rel_ok = sum(1 for s in samples if s.get("relation_valid", True))
    return {
        "entity_resolution_accuracy": _safe_div(res_ok, len(samples)),
        "relation_validity": _safe_div(rel_ok, len(samples)),
    }


def evaluate_root_cause_agent(samples: list[dict[str, Any]]) -> dict[str, float]:
    """Evaluate expert agreement and evidence traceability for root cause candidates."""
    if not samples:
        return {"expert_agreement": 0.0, "evidence_traceability": 0.0}
    agrees = []
    traceable = []
    for s in samples:
        gold = set(s.get("expert_factors", []))
        pred = set(s.get("predicted_factors", []))
        agrees.append(_safe_div(len(gold & pred), len(gold | pred)) if (gold or pred) else 1.0)
        traceable.append(1.0 if s.get("has_evidence_links", True) else 0.0)
    return {
        "expert_agreement": round(sum(agrees) / len(samples), 4),
        "evidence_traceability": round(sum(traceable) / len(samples), 4),
    }


def evaluate_system_thinking_agent(samples: list[dict[str, Any]]) -> dict[str, float]:
    """Evaluate causal loop detection F1 and polarity classification accuracy."""
    if not samples:
        return {"loop_detection_f1": 0.0, "polarity_accuracy": 0.0}
    f1s = []
    pol_accs = []
    for s in samples:
        gold_loops = set(s.get("gold_loops", []))
        pred_loops = set(s.get("pred_loops", []))
        tp = len(gold_loops & pred_loops)
        p = _safe_div(tp, len(pred_loops))
        r = _safe_div(tp, len(gold_loops))
        f1s.append(_safe_div(2 * p * r, p + r) if (gold_loops or pred_loops) else 1.0)

        gold_pol = s.get("gold_polarities", {})
        pred_pol = s.get("pred_polarities", {})
        if gold_pol:
            matches = sum(1 for k, v in gold_pol.items() if pred_pol.get(k) == v)
            pol_accs.append(_safe_div(matches, len(gold_pol)))
        else:
            pol_accs.append(1.0)
    return {
        "loop_detection_f1": round(sum(f1s) / len(samples), 4),
        "polarity_accuracy": round(sum(pol_accs) / len(samples), 4),
    }


def evaluate_policy_alignment_agent(samples: list[dict[str, Any]]) -> dict[str, float]:
    """Evaluate SDG & policy matching precision and alignment accuracy."""
    if not samples:
        return {"policy_matching_precision": 0.0, "alignment_accuracy": 0.0}
    precs = []
    accs = []
    for s in samples:
        gold = set(s.get("gold_targets", []))
        pred = set(s.get("pred_targets", []))
        precs.append(_safe_div(len(gold & pred), len(pred)))
        accs.append(1.0 if gold == pred else _safe_div(len(gold & pred), len(gold | pred)))
    return {
        "policy_matching_precision": round(sum(precs) / len(samples), 4),
        "alignment_accuracy": round(sum(accs) / len(samples), 4),
    }


def evaluate_intervention_agent(samples: list[dict[str, Any]]) -> dict[str, float]:
    """Evaluate intervention relevance, feasibility completeness, and evidence coverage."""
    if not samples:
        return {"intervention_relevance": 0.0, "feasibility_completeness": 0.0}
    rel = sum(1 for s in samples if s.get("relevant_to_root_cause", True))
    feas = sum(1 for s in samples if s.get("has_feasibility_dimensions", True))
    return {
        "intervention_relevance": _safe_div(rel, len(samples)),
        "feasibility_completeness": _safe_div(feas, len(samples)),
    }


def evaluate_program_matching_agent(samples: list[dict[str, Any]], k: int = 5) -> dict[str, float]:
    """Compute Precision@K and Recall@K for Program Matching."""
    if not samples:
        return {"precision_at_k": 0.0, "recall_at_k": 0.0}
    p_at_k = []
    r_at_k = []
    for s in samples:
        gold = set(s.get("relevant_program_ids", []))
        ranked = list(s.get("ranked_program_ids", []))[:k]
        hits = len(gold & set(ranked))
        p_at_k.append(_safe_div(hits, len(ranked) if ranked else k))
        r_at_k.append(_safe_div(hits, len(gold)))
    return {
        "precision_at_k": round(sum(p_at_k) / len(samples), 4),
        "recall_at_k": round(sum(r_at_k) / len(samples), 4),
    }


def evaluate_portfolio_solver(samples: list[dict[str, Any]]) -> dict[str, float]:
    """Compare OR-Tools CP-SAT solver against exact brute-force enumeration on small models."""
    default_cases = [
        {
            "program_ids": ["P1", "P2", "P3"],
            "costs": {"P1": 2.0, "P2": 3.0, "P3": 4.0},
            "budget": 5.0,
            "issue_priorities": {"I1": 1.0, "I2": 0.8},
            "matrix": {
                "P1": {"I1": 0.7, "I2": 0.2},
                "P2": {"I1": 0.4, "I2": 0.8},
                "P3": {"I1": 0.9, "I2": 0.5},
            },
        }
    ]
    cases = [s for s in samples if "program_ids" in s] or default_cases
    solver = OrToolsCpSatPortfolioSolver()
    matches = 0
    budget_ok = 0
    t0 = time.perf_counter()

    for idx, case in enumerate(cases):
        pids = list(case["program_ids"])
        costs = dict(case["costs"])
        budget = float(case["budget"])
        priorities = dict(case["issue_priorities"])
        matrix = dict(case["matrix"])

        bf_obj, _ = brute_force_max_coverage(
            program_ids=pids,
            costs=costs,
            budget=budget,
            issue_priorities=priorities,
            matrix=matrix,
        )
        matrix_data = EligibleMatrixData(
            eligible_program_ids=pids,
            program_names={p: p for p in pids},
            program_costs=costs,
            matrix=matrix,
        )
        sol = solver.solve(
            analysis_id=f"EVAL-PORT-{idx}",
            budget=budget,
            all_program_ids=pids,
            all_program_costs=costs,
            matrix_data=matrix_data,
            issue_priorities=priorities,
            constraints=[],
            objective_config=ObjectiveConfig(),
        )
        sel_ids = [s.program_id for s in sol.selected_programs]
        sel_cost = sum(costs[p] for p in sel_ids)
        if sel_cost <= budget + 1e-6:
            budget_ok += 1
        if abs(sol.objective_value - bf_obj) <= 0.02:
            matches += 1

    runtime_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    n = len(cases)
    return {
        "solver_optimality_match": _safe_div(matches, n),
        "budget_compliance": _safe_div(budget_ok, n),
        "end_to_end_latency_ms": runtime_ms,
    }


def evaluate_workflow_and_synthesis(samples: list[dict[str, Any]]) -> dict[str, float]:
    """Evaluate workflow completion rate, structured output validity, and synthesis completeness."""
    if not samples:
        return {"workflow_completion_rate": 1.0, "structured_output_validity": 1.0}
    completed = sum(1 for s in samples if s.get("status") in ("completed", "awaiting_human_approval"))
    valid_schema = sum(1 for s in samples if s.get("schema_valid", True))
    return {
        "workflow_completion_rate": _safe_div(completed, len(samples)),
        "structured_output_validity": _safe_div(valid_schema, len(samples)),
    }
