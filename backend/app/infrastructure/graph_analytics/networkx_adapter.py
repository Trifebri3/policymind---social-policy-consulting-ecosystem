"""NetworkX adapter for centrality, community detection, and path analytics on subgraphs."""

import importlib.util
from typing import Any

import networkx as nx

from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema

_HAS_LEIDEN = importlib.util.find_spec("leidenalg") is not None and importlib.util.find_spec("igraph") is not None


def build_nx_graph(
    nodes: list[GraphNodeSchema],
    relationships: list[GraphRelationshipSchema],
    directed: bool = True,
) -> nx.Graph | nx.DiGraph:
    """Build an unweighted NetworkX graph from projected nodes and relationships."""
    g: nx.Graph | nx.DiGraph = nx.DiGraph() if directed else nx.Graph()
    for n in nodes:
        g.add_node(n.id, canonical_name=n.canonical_name, node_type=n.node_type, domain=n.domain)
    for r in relationships:
        if r.source_node_id in g and r.target_node_id in g:
            g.add_edge(
                r.source_node_id,
                r.target_node_id,
                relationship_id=r.relationship_id,
                relationship_type=r.relationship_type,
            )
    return g


def compute_centrality_metrics(
    g: nx.Graph | nx.DiGraph,
    algorithms: list[str],
) -> dict[str, dict[str, float]]:
    """Compute requested centrality metrics normalized to [0, 1] where applicable."""
    if g.number_of_nodes() == 0:
        return {}

    metrics: dict[str, dict[str, float]] = {str(nid): {} for nid in g.nodes()}

    if "degree" in algorithms:
        deg = nx.degree_centrality(g)
        for nid, val in deg.items():
            metrics[str(nid)]["degree"] = round(float(val), 6)

    if "betweenness" in algorithms:
        bet = nx.betweenness_centrality(g, normalized=True)
        for nid, val in bet.items():
            metrics[str(nid)]["betweenness"] = round(float(val), 6)

    if "closeness" in algorithms:
        clo = nx.closeness_centrality(g, wf_improved=True)
        for nid, val in clo.items():
            metrics[str(nid)]["closeness"] = round(float(val), 6)

    if "pagerank" in algorithms:
        if g.number_of_edges() == 0:
            uniform = round(1.0 / g.number_of_nodes(), 6)
            for nid in g.nodes():
                metrics[str(nid)]["pagerank"] = uniform
        else:
            pr = nx.pagerank(g)
            for nid, val in pr.items():
                metrics[str(nid)]["pagerank"] = round(float(val), 6)

    return metrics


def detect_communities_nx(
    g: nx.Graph | nx.DiGraph,
    algorithm: str = "louvain",
    resolution: float = 1.0,
    seed: int = 42,
    include_isolated: bool = False,
) -> tuple[list[set[str]], float | None, bool, list[str]]:
    """Run community detection on an undirected view of the projected graph."""
    undirected = g.to_undirected() if g.is_directed() else g.copy()
    if not include_isolated:
        isolated = list(nx.isolates(undirected))
        undirected.remove_nodes_from(isolated)

    if undirected.number_of_nodes() == 0:
        return [], None, False, ["No connected nodes available for community detection after filtering."]

    warnings: list[str] = []
    fallback_used = False
    chosen = algorithm

    if algorithm == "leiden":
        if not _HAS_LEIDEN:
            fallback_used = True
            chosen = "louvain"
            warnings.append("leidenalg/igraph is not installed; falling back explicitly to Louvain.")

    if chosen == "louvain":
        if undirected.number_of_edges() == 0:
            comms = [{str(n)} for n in undirected.nodes()]
            mod = 0.0
        else:
            comms_raw = nx.community.louvain_communities(undirected, resolution=resolution, seed=seed)
            comms = [{str(n) for n in c} for c in comms_raw]
            mod = round(float(nx.community.modularity(undirected, comms)), 6)
        return comms, mod, fallback_used, warnings

    if chosen == "label_propagation":
        comms_raw = nx.community.label_propagation_communities(undirected)
        comms = [{str(n) for n in c} for c in comms_raw]
        mod = round(float(nx.community.modularity(undirected, comms)), 6) if undirected.number_of_edges() > 0 else 0.0
        return comms, mod, fallback_used, warnings

    raise ValueError(f"Unsupported community detection algorithm: '{algorithm}'")
