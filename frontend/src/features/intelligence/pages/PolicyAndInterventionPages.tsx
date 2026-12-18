import { useQuery } from "@tanstack/react-query";
import { useOutletContext } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Alert, Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { intelligenceService } from "@/services/intelligence-service";
import type { OrchestrationRunResponse } from "@/types/intelligence";

export function PolicyAlignmentPage() {
  const { run } = useOutletContext<{ run: OrchestrationRunResponse }>();
  const alignId = run.state.alignment_analysis_id;

  const query = useQuery({
    queryKey: ["alignment", alignId],
    queryFn: ({ signal }) => intelligenceService.getAlignmentAnalysis(alignId!, signal),
    enabled: Boolean(alignId),
  });

  if (!alignId) return <EmptyState title="No Alignment Analysis" description="Not generated for this workflow run." />;
  if (query.isLoading) return <LoadingState message="Loading SDG & Policy Alignment..." />;
  if (query.isError) return <ErrorState description="Failed to load Alignment Analysis." />;

  const sdgs = (query.data?.sdg_alignments as Array<Record<string, unknown>>) || [];
  const gaps = (query.data?.policy_gaps as Array<Record<string, unknown>>) || [];

  return (
    <div className="space-y-4">
      <Alert variant="info">
        Policy alignment indicates structural or textual relevance, not demonstrated policy impact. Taxonomies are
        versioned by official framework release.
      </Alert>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card>
          <CardHeader>
            <CardTitle>SDG Alignments ({sdgs.length})</CardTitle>
            <CardDescription>Matched Goals & Targets with evidence</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            {sdgs.map((s, i) => (
              <div key={i} className="rounded border border-[var(--pm-border)] p-3">
                <div className="flex justify-between">
                  <span className="font-semibold">{String(s.target_code || s.goal_code || "SDG")}</span>
                  <Badge>{String(s.alignment_type || "aligned")}</Badge>
                </div>
                <p className="text-xs text-[var(--pm-text-muted)] mt-1">{String(s.explanation || "")}</p>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Policy Gaps ({gaps.length})</CardTitle>
            <CardDescription>Unaddressed mandates or monitoring gaps</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            {gaps.length === 0 ? (
              <p className="text-[var(--pm-text-muted)]">No policy gaps flagged.</p>
            ) : (
              gaps.map((g, i) => (
                <div key={i} className="rounded border border-[var(--pm-border)] p-3">
                  <Badge variant="warning">{String(g.gap_type || "gap")}</Badge>
                  <p className="text-xs mt-1">{String(g.description || "")}</p>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export function InterventionDesignPage() {
  const { run } = useOutletContext<{ run: OrchestrationRunResponse }>();
  const intId = run.state.intervention_analysis_id;

  const query = useQuery({
    queryKey: ["interventions", intId],
    queryFn: ({ signal }) => intelligenceService.getInterventionAnalysis(intId!, signal),
    enabled: Boolean(intId),
  });

  if (!intId) return <EmptyState title="No Intervention Design" description="Not generated for this workflow run." />;
  if (query.isLoading) return <LoadingState message="Loading intervention alternatives..." />;
  if (query.isError) return <ErrorState description="Failed to load Interventions." />;

  const candidates = (query.data?.interventions as Array<Record<string, unknown>>) || [];

  return (
    <div className="space-y-4">
      <Alert variant="info">
        AI-generated intervention alternatives require institutional feasibility review and cannot be adopted
        automatically as final policy decisions.
      </Alert>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {candidates.map((c, i) => (
          <Card key={String(c.intervention_id || i)}>
            <CardHeader className="flex flex-row items-start justify-between gap-2">
              <div>
                <CardTitle>{String(c.title || c.name || "Intervention")}</CardTitle>
                <CardDescription>Horizon: {String(c.time_horizon || "medium_term")}</CardDescription>
              </div>
              <Badge variant="accent">{String(c.validation_status || "unvalidated")}</Badge>
            </CardHeader>
            <CardContent className="text-sm space-y-2">
              <p className="text-[var(--pm-text-muted)]">{String(c.description || "")}</p>
              {Boolean(c.expected_outcome) && (
                <p className="text-xs"><strong>Expected Outcome:</strong> {String(c.expected_outcome)}</p>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
