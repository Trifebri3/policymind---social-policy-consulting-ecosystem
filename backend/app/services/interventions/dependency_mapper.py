"""Bounded intervention dependency graph mapper with cycle and prerequisite detection."""

from dataclasses import dataclass, field
import uuid

import networkx as nx

from app.schemas.nlp.interventions import DependencySchema, InterventionCandidateSchema


@dataclass
class DependencyAnalysisResult:
    dependencies: list[DependencySchema] = field(default_factory=list)
    circular_cycles: list[list[str]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def map_intervention_dependencies(
    *,
    analysis_id: str,
    candidates: list[InterventionCandidateSchema],
    explicit_dependencies: list[DependencySchema] | None = None,
) -> DependencyAnalysisResult:
    """Build directed dependency links (short -> medium -> long per point) and validate DAG properties."""
    deps: list[DependencySchema] = list(explicit_dependencies or [])
    if not deps:
        by_point: dict[str, dict[str, InterventionCandidateSchema]] = {}
        for c in candidates:
            for pt_id in c.intervention_point_ids:
                by_point.setdefault(pt_id, {})[c.time_horizon] = c

        for pt_id, horizon_map in by_point.items():
            st = horizon_map.get("short_term")
            mt = horizon_map.get("medium_term")
            lt = horizon_map.get("long_term")
            if st and mt:
                deps.append(
                    DependencySchema(
                        dependency_id=f"DEP-{uuid.uuid4().hex[:10].upper()}",
                        analysis_id=analysis_id,
                        source_intervention_id=st.intervention_id,
                        target_intervention_id=mt.intervention_id,
                        dependency_type="enables",
                        rationale=f"Short-term capacity building prepares ground for medium-term strengthening at {pt_id}.",
                        assumptions=["Sequence is a planning hypothesis, not a mandatory prerequisite."],
                        validation_status="unvalidated",
                    )
                )
            if mt and lt:
                deps.append(
                    DependencySchema(
                        dependency_id=f"DEP-{uuid.uuid4().hex[:10].upper()}",
                        analysis_id=analysis_id,
                        source_intervention_id=mt.intervention_id,
                        target_intervention_id=lt.intervention_id,
                        dependency_type="enables",
                        rationale=f"Medium-term institutional mechanisms support long-term structural transformation at {pt_id}.",
                        assumptions=["Sequence is a planning hypothesis, not a mandatory prerequisite."],
                        validation_status="unvalidated",
                    )
                )

    return validate_dependency_graph(candidates=candidates, dependencies=deps)


def validate_dependency_graph(
    *,
    candidates: list[InterventionCandidateSchema],
    dependencies: list[DependencySchema],
) -> DependencyAnalysisResult:
    """Detect circular dependencies and missing prerequisites in a bounded dependency graph."""
    valid_ids = {c.intervention_id for c in candidates}
    graph = nx.DiGraph()
    for cid in valid_ids:
        graph.add_node(cid)

    warnings: list[str] = []
    for d in dependencies:
        if d.source_intervention_id not in valid_ids or d.target_intervention_id not in valid_ids:
            warnings.append(
                f"Dependency '{d.dependency_id}' references missing intervention ID "
                f"({d.source_intervention_id} -> {d.target_intervention_id})."
            )
            continue
        graph.add_edge(d.source_intervention_id, d.target_intervention_id, dep_type=d.dependency_type)

    cycles = [list(c) for c in nx.simple_cycles(graph, length_bound=10)]
    if cycles:
        warnings.append(f"Detected {len(cycles)} circular dependency cycle(s) requiring resolution.")

    return DependencyAnalysisResult(
        dependencies=dependencies,
        circular_cycles=cycles,
        warnings=warnings,
    )
