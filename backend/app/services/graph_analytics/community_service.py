"""Community detection service (Louvain, Leiden fallback, Label Propagation)."""

from datetime import UTC, datetime
import time

from app.infrastructure.graph_analytics.networkx_adapter import (
    build_nx_graph,
    detect_communities_nx,
)
from app.schemas.nlp.graph_analytics import (
    CommunityRequest,
    CommunityResponse,
    CommunitySchema,
)
from app.services.graph.graph_repository import GraphRepository
from app.services.graph_analytics.graph_projection_service import (
    project_subgraph,
    scope_to_filter_spec,
)


def run_community_detection(
    repo: GraphRepository,
    request: CommunityRequest,
) -> CommunityResponse:
    """Detect structural communities on a controlled subgraph projection."""
    t0 = time.perf_counter()
    spec = scope_to_filter_spec(request.scope)
    nodes, rels = project_subgraph(repo, spec)
    nodes_by_id = {n.id: n for n in nodes}

    g = build_nx_graph(nodes, rels, directed=False)
    comm_sets, modularity, fallback_used, warnings = detect_communities_nx(
        g,
        algorithm=request.algorithm,
        resolution=request.resolution,
        seed=request.random_seed,
        include_isolated=request.include_isolated_nodes,
    )

    communities: list[CommunitySchema] = []
    for idx, members in enumerate(sorted(comm_sets, key=len, reverse=True), start=1):
        internal = 0
        external = 0
        for r in rels:
            s_in = r.source_node_id in members
            t_in = r.target_node_id in members
            if s_in and t_in:
                internal += 1
            elif s_in or t_in:
                external += 1

        # Auto-suggested descriptive label marked explicitly as machine-generated
        sample_names = [nodes_by_id[m].canonical_name for m in sorted(members)[:2] if m in nodes_by_id]
        auto_label = f"[auto-suggested] Cluster {idx}: {', '.join(sample_names)}"

        communities.append(
            CommunitySchema(
                community_id=f"COM-{idx:03d}",
                auto_suggested_label=auto_label,
                member_node_ids=sorted(members),
                node_count=len(members),
                internal_relationship_count=internal,
                external_relationship_count=external,
            )
        )

    return CommunityResponse(
        algorithm=request.algorithm if not fallback_used else "louvain",
        fallback_used=fallback_used,
        modularity=modularity,
        community_count=len(communities),
        communities=communities,
        configuration={
            "requested_algorithm": request.algorithm,
            "resolution": request.resolution,
            "random_seed": request.random_seed,
            "include_isolated_nodes": request.include_isolated_nodes,
        },
        executed_at=datetime.now(UTC),
        execution_ms=round((time.perf_counter() - t0) * 1000.0, 4),
        warnings=warnings,
    )
