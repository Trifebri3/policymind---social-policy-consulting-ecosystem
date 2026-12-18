import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import cytoscape, { type Core } from "cytoscape";
import { Maximize2, PlusCircle } from "lucide-react";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Alert, Badge, Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { intelligenceService } from "@/services/intelligence-service";
import type { GraphEdgeItem, GraphNodeItem } from "@/types/intelligence";

export function KnowledgeGraphPage() {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const cyRef = useRef<Core | null>(null);

  const [typeFilter, setTypeFilter] = useState("all");
  const [layoutName, setLayoutName] = useState<"cose" | "breadthfirst" | "circle">("cose");
  const [selectedNode, setSelectedNode] = useState<GraphNodeItem | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<GraphEdgeItem | null>(null);
  const [extraNodes, setExtraNodes] = useState<GraphNodeItem[]>([]);
  const [extraEdges, setExtraEdges] = useState<GraphEdgeItem[]>([]);

  const graphQuery = useQuery({
    queryKey: ["knowledge-graph", "bounded"],
    queryFn: ({ signal }) => intelligenceService.getGraphBounded(30, signal),
  });

  const allNodes = [...(graphQuery.data?.nodes || []), ...extraNodes].filter(
    (n, i, arr) => arr.findIndex((x) => x.id === n.id) === i
  );
  const visibleNodes = allNodes.filter((n) => typeFilter === "all" || n.node_type === typeFilter);
  const visibleNodeIds = new Set(visibleNodes.map((n) => n.id));
  const allEdges = [...(graphQuery.data?.relationships || []), ...extraEdges].filter(
    (e, i, arr) => arr.findIndex((x) => x.relationship_id === e.relationship_id) === i
  );
  const visibleEdges = allEdges.filter(
    (e) => visibleNodeIds.has(e.source_node_id) && visibleNodeIds.has(e.target_node_id)
  );

  useEffect(() => {
    if (!containerRef.current || visibleNodes.length === 0) return;

    const cy = cytoscape({
      container: containerRef.current,
      elements: [
        ...visibleNodes.map((n) => ({
          data: { id: n.id, label: n.canonical_name, node_type: n.node_type, raw: n },
        })),
        ...visibleEdges.map((e) => ({
          data: {
            id: e.relationship_id,
            source: e.source_node_id,
            target: e.target_node_id,
            label: e.relationship_type,
            raw: e,
          },
        })),
      ],
      style: [
        {
          selector: "node",
          style: {
            "background-color": "#123C35",
            label: "data(label)",
            color: "#202C27",
            "font-size": "11px",
            "text-valign": "bottom",
            "text-margin-y": 4,
          },
        },
        {
          selector: "edge",
          style: {
            width: 2,
            "line-color": "#6B7770",
            "target-arrow-color": "#6B7770",
            "target-arrow-shape": "triangle",
            "curve-style": "bezier",
            label: "data(label)",
            "font-size": "9px",
          },
        },
      ],
      layout: { name: layoutName },
    });

    cy.on("tap", "node", (evt) => {
      setSelectedEdge(null);
      setSelectedNode(evt.target.data("raw") as GraphNodeItem);
    });
    cy.on("tap", "edge", (evt) => {
      setSelectedNode(null);
      setSelectedEdge(evt.target.data("raw") as GraphEdgeItem);
    });

    cyRef.current = cy;
    return () => {
      cy.destroy();
      cyRef.current = null;
    };
  }, [layoutName, visibleNodes.length, visibleEdges.length]);

  async function expandSelected() {
    if (!selectedNode) return;
    const res = await intelligenceService.getGraphNeighborhood(selectedNode.id);
    setExtraNodes((prev) => [...prev, ...res.nodes]);
    setExtraEdges((prev) => [...prev, ...res.relationships]);
  }

  return (
    <div className="space-y-4">
      <Alert variant="info">
        Graph traversal is bounded (30 nodes initial cap) with lazy expansion. Structural connectivity in the Knowledge
        Graph does not prove empirical causality.
      </Alert>

      <div className="flex flex-wrap items-center gap-3">
        <Select
          aria-label="Filter node type"
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          options={[
            { value: "all", label: "All Node Types" },
            { value: "Issue", label: "Issue" },
            { value: "Cause", label: "Cause" },
            { value: "Impact", label: "Impact" },
            { value: "Policy", label: "Policy" },
            { value: "Program", label: "Program" },
            { value: "Evidence", label: "Evidence" },
          ]}
        />
        <Select
          aria-label="Graph layout"
          value={layoutName}
          onChange={(e) => setLayoutName(e.target.value as "cose" | "breadthfirst" | "circle")}
          options={[
            { value: "cose", label: "Force-Directed (COSE)" },
            { value: "breadthfirst", label: "Hierarchical" },
            { value: "circle", label: "Circular" },
          ]}
        />
        <Button size="sm" variant="outline" onClick={() => cyRef.current?.fit()}>
          <Maximize2 className="h-4 w-4" />
          Fit Screen
        </Button>
        {selectedNode && (
          <Button size="sm" variant="secondary" onClick={expandSelected}>
            <PlusCircle className="h-4 w-4" />
            Expand Neighborhood
          </Button>
        )}
      </div>

      {graphQuery.isLoading ? (
        <LoadingState message="Loading bounded Knowledge Graph..." />
      ) : graphQuery.isError ? (
        <ErrorState description="Failed to load Knowledge Graph." onRetry={() => graphQuery.refetch()} />
      ) : visibleNodes.length === 0 ? (
        <EmptyState title="Knowledge Graph is empty" description="Publish reviewed knowledge to populate graph nodes." />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div
            ref={containerRef}
            aria-label="Knowledge Graph Canvas"
            className="lg:col-span-2 h-[440px] rounded-[var(--pm-radius-lg)] border border-[var(--pm-border)] bg-[var(--pm-surface)]"
          />
          <Card>
            <CardHeader>
              <CardTitle>Inspector</CardTitle>
            </CardHeader>
            <CardContent className="text-sm space-y-2">
              {selectedNode ? (
                <>
                  <Badge>{selectedNode.node_type}</Badge>
                  <p className="font-semibold">{selectedNode.canonical_name}</p>
                  <p className="text-xs text-[var(--pm-text-muted)]">ID: {selectedNode.id}</p>
                  <p className="text-xs">Validation: {selectedNode.validation_status}</p>
                </>
              ) : selectedEdge ? (
                <>
                  <Badge>{selectedEdge.relationship_type}</Badge>
                  <p className="text-xs">
                    {selectedEdge.source_node_id} → {selectedEdge.target_node_id}
                  </p>
                  <p className="text-xs">Causal Status: {selectedEdge.causal_status || "association"}</p>
                  <p className="text-xs">Validation: {selectedEdge.validation_status}</p>
                </>
              ) : (
                <p className="text-[var(--pm-text-muted)]">Select a node or edge to inspect provenance.</p>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
