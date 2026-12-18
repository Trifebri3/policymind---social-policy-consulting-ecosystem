import { useQuery } from "@tanstack/react-query";
import { useOutletContext } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Alert, Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { intelligenceService } from "@/services/intelligence-service";
import type { OrchestrationRunResponse } from "@/types/intelligence";

export function SystemThinkingPage() {
  const { run } = useOutletContext<{ run: OrchestrationRunResponse }>();
  const stId = run.state.system_thinking_analysis_id;

  const stQuery = useQuery({
    queryKey: ["system-thinking", stId],
    queryFn: ({ signal }) => intelligenceService.getSystemThinkingAnalysis(stId!, signal),
    enabled: Boolean(stId),
  });

  if (!stId) {
    return (
      <EmptyState
        title="No System Thinking model linked"
        description="This workflow run did not produce a System Thinking analysis ID."
      />
    );
  }
  if (stQuery.isLoading) return <LoadingState message="Loading Causal Loop Diagram..." />;
  if (stQuery.isError) return <ErrorState description="Failed to load System Thinking analysis." />;

  const variables = (stQuery.data?.variables as Array<Record<string, unknown>>) || [];
  const relationships = (stQuery.data?.relationships as Array<Record<string, unknown>>) || [];
  const loops = (stQuery.data?.feedback_loops as Array<Record<string, unknown>>) || [];

  return (
    <div className="space-y-4">
      <Alert variant="info">
        Qualitative Causal Loop Diagram (CLD) viewer mode. Links with <strong>unknown</strong> polarity are kept
        unclassified and are never forced into Reinforcing (R) or Balancing (B) loops.
      </Alert>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card>
          <CardHeader>
            <CardTitle>System Variables ({variables.length})</CardTitle>
            <CardDescription>Conceptual system state variables</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            {variables.map((v, i) => (
              <Badge key={i}>{String(v.name || v.canonical_name || "Variable")}</Badge>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Feedback Loops ({loops.length})</CardTitle>
            <CardDescription>Reinforcing (R), Balancing (B), and Unclassified</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            {loops.length === 0 ? (
              <p className="text-[var(--pm-text-muted)]">No closed feedback loops detected.</p>
            ) : (
              loops.map((l, i) => (
                <div key={i} className="rounded border border-[var(--pm-border)] p-2.5">
                  <Badge variant={l.loop_type === "reinforcing" ? "warning" : "default"}>
                    {String(l.loop_type || "unclassified")}
                  </Badge>
                  <p className="mt-1 text-xs">{String(l.description || JSON.stringify(l.node_sequence || []))}</p>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Causal Links & Polarity ({relationships.length})</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          {relationships.map((r, i) => (
            <div key={i} className="flex items-center justify-between border-b border-[var(--pm-border)] pb-2">
              <span>
                {String(r.source_variable_name || r.source_variable_id)} →{" "}
                {String(r.target_variable_name || r.target_variable_id)}
              </span>
              <div className="flex gap-1.5">
                <Badge variant={r.polarity === "unknown" ? "warning" : "default"}>
                  Polarity: {String(r.polarity || "unknown")}
                </Badge>
                {Boolean(r.has_delay) && <Badge variant="accent">Delay</Badge>}
              </div>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
