"""Bounded shortest-path and multi-hop path discovery with evidence & consistency metrics."""

import time
import uuid

import networkx as nx

from app.infrastructure.graph_analytics.networkx_adapter import build_nx_graph
from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.schemas.nlp.graph_traversal import (
    GraphPathsRequest,
    GraphPathsResponse,
    MultiHopPathSchema,
)
from app.services.graph.graph_repository import GraphRepository
from app.services.graph_analytics.graph_filter_service import APPROVED_VALIDATION_STATUSES
from app.services.graph_analytics.graph_projection_service import (
    GraphAnalyticsError,
    project_subgraph,
)


def find_multi_hop_paths(
    repo: GraphRepository,
    request: GraphPathsRequest,
) -> GraphPathsResponse:
    """Discover bounded shortest or simple paths between start_node_id and end_node_id."""
    t0 = time.perf_counter()
    start_node = repo.get_node(request.start_node_id)
    if start_node is None:
        raise GraphAnalyticsError("GRAPH_NODE_NOT_FOUND", f"Start node '{request.start_node_id}' not found.", 404)
    end_node = repo.get_node(request.end_node_id)
    if end_node is None:
        raise GraphAnalyticsError("GRAPH_NODE_NOT_FOUND", f"End node '{request.end_node_id}' not found.", 404)

    nodes, rels = project_subgraph(repo, request.filters)
    nodes_by_id = {n.id: n for n in nodes}
    if request.start_node_id not in nodes_by_id or request.end_node_id not in nodes_by_id:
        return GraphPathsResponse(
            start_node_id=request.start_node_id,
            end_node_id=request.end_node_id,
            paths_found=0,
            paths=[],
            execution_ms=round((time.perf_counter() - t0) * 1000.0, 4),
        )

    g = build_nx_graph(nodes, rels, directed=True)
    rel_lookup: dict[tuple[str, str], GraphRelationshipSchema] = {
        (r.source_node_id, r.target_node_id): r for r in rels
    }

    raw_node_paths: list[list[str]] = []
    try:
        if request.shortest_only:
            sp = nx.shortest_path(g, source=request.start_node_id, target=request.end_node_id)
            if len(sp) - 1 <= request.max_hops:
                raw_node_paths.append([str(x) for x in sp])
        else:
            for path in nx.all_simple_paths(
                g,
                source=request.start_node_id,
                target=request.end_node_id,
                cutoff=request.max_hops,
            ):
                raw_node_paths.append([str(x) for x in path])
                if len(raw_node_paths) >= request.maximum_paths:
                    break
    except nx.NetworkXNoPath:
        raw_node_paths = []

    built_paths: list[MultiHopPathSchema] = []
    for node_ids in raw_node_paths:
        ordered_nodes = [nodes_by_id[nid] for nid in node_ids]
        ordered_rels = [rel_lookup[(node_ids[i], node_ids[i + 1])] for i in range(len(node_ids) - 1)]
        if not ordered_rels:
            continue

        ev_refs = [r.evidence_id for r in ordered_rels if r.evidence_id]
        ev_cov = round(len(ev_refs) / len(ordered_rels), 4)
        val_cov = round(
            sum(1 for r in ordered_rels if r.validation_status in APPROVED_VALIDATION_STATUSES)
            / len(ordered_rels),
            4,
        )
        t_scopes = {r.temporal_scope for r in ordered_rels if r.temporal_scope}
        g_scopes = {r.geographic_scope for r in ordered_rels if r.geographic_scope}

        built_paths.append(
            MultiHopPathSchema(
                path_id=f"PTH-{uuid.uuid4().hex[:8].upper()}",
                start_node=start_node,
                end_node=end_node,
                ordered_nodes=ordered_nodes,
                ordered_relationships=ordered_rels,
                path_length=len(ordered_rels),
                relationship_count=len(ordered_rels),
                evidence_references=ev_refs,
                evidence_coverage=ev_cov,
                validation_coverage=val_cov,
                temporal_consistency="consistent" if len(t_scopes) <= 1 else "mixed",
                geographic_consistency="consistent" if len(g_scopes) <= 1 else "mixed",
                relationship_type_sequence=[r.relationship_type for r in ordered_rels],
            )
        )

    return GraphPathsResponse(
        start_node_id=request.start_node_id,
        end_node_id=request.end_node_id,
        paths_found=len(built_paths),
        paths=built_paths,
        execution_ms=round((time.perf_counter() - t0) * 1000.0, 4),
    )
