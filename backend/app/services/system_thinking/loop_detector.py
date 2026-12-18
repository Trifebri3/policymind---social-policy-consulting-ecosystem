"""Bounded feedback loop detector using SCC decomposition and length-bounded simple cycles."""

from dataclasses import dataclass
import time

import networkx as nx


@dataclass(frozen=True)
class DetectedCycle:
    variable_ids: list[str]  # ordered cycle nodes [v0, v1, ..., v0]
    relationship_ids: list[str]


def _canonical_cycle_key(nodes: list[str]) -> tuple[str, ...]:
    """Rotate cycle (without closing duplicate) so the lexicographically smallest node is first."""
    if not nodes:
        return ()
    min_idx = min(range(len(nodes)), key=lambda i: nodes[i])
    return tuple(nodes[min_idx:] + nodes[:min_idx])


def detect_feedback_loops(
    graph: nx.DiGraph,
    *,
    max_loop_length: int = 6,
    max_loops: int = 100,
    query_timeout_seconds: float = 5.0,
) -> tuple[list[DetectedCycle], bool]:
    """Detect bounded simple cycles within strongly connected components.

    Returns (cycles, timed_out).
    """
    start = time.perf_counter()
    cycles: list[DetectedCycle] = []
    seen_keys: set[tuple[str, ...]] = set()
    timed_out = False

    sccs = [c for c in nx.strongly_connected_components(graph) if len(c) >= 2]
    for scc_nodes in sccs:
        if len(cycles) >= max_loops:
            break
        if (time.perf_counter() - start) > query_timeout_seconds:
            timed_out = True
            break

        sub = graph.subgraph(scc_nodes)
        for raw_cycle in nx.simple_cycles(sub, length_bound=max_loop_length):
            if (time.perf_counter() - start) > query_timeout_seconds:
                timed_out = True
                break
            if len(raw_cycle) < 2 or len(raw_cycle) > max_loop_length:
                continue

            key = _canonical_cycle_key(raw_cycle)
            if key in seen_keys:
                continue
            seen_keys.add(key)

            rel_ids: list[str] = []
            valid = True
            for idx in range(len(raw_cycle)):
                u = raw_cycle[idx]
                v = raw_cycle[(idx + 1) % len(raw_cycle)]
                edge_data = graph.get_edge_data(u, v)
                if not edge_data or "relationship_id" not in edge_data:
                    valid = False
                    break
                rel_ids.append(edge_data["relationship_id"])

            if valid and len(rel_ids) == len(raw_cycle):
                cycles.append(
                    DetectedCycle(
                        variable_ids=list(raw_cycle) + [raw_cycle[0]],
                        relationship_ids=rel_ids,
                    )
                )
                if len(cycles) >= max_loops:
                    break

    return cycles, timed_out
