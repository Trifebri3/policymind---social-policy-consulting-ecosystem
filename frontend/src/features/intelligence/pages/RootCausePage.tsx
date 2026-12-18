import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useOutletContext } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Alert, Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { intelligenceService } from "@/services/intelligence-service";
import type { OrchestrationRunResponse } from "@/types/intelligence";

export function RootCausePage() {
  const { run } = useOutletContext<{ run: OrchestrationRunResponse }>();
  const rcaId = run.state.root_cause_analysis_id;
  const [roleFilter, setRoleFilter] = useState("all");

  const rcaQuery = useQuery({
    queryKey: ["root-cause", rcaId],
    queryFn: ({ signal }) => intelligenceService.getRootCauseAnalysis(rcaId!, signal),
    enabled: Boolean(rcaId),
  });

  if (!rcaId) {
    return (
      <EmptyState
        title="No Root Cause Analysis linked"
        description="This workflow run did not produce a Root Cause Analysis ID."
      />
    );
  }
  if (rcaQuery.isLoading) return <LoadingState message="Loading root cause candidates..." />;
  if (rcaQuery.isError) return <ErrorState description="Failed to load Root Cause Analysis." />;

  const candidates = ((rcaQuery.data?.candidates as Array<Record<string, unknown>>) || []).filter(
    (c) => roleFilter === "all" || c.factor_role === roleFilter
  );

  return (
    <div className="space-y-4">
      <Alert variant="info">
        Factor rankings combine evidence support and domain criteria; deeper graph nodes are not automatically treated as
        root causes. Unvalidated hypotheses remain labeled as hypotheses.
      </Alert>

      <div className="flex justify-end">
        <Select
          aria-label="Filter factor category"
          value={roleFilter}
          onChange={(e) => setRoleFilter(e.target.value)}
          options={[
            { value: "all", label: "All Factor Categories" },
            { value: "symptom", label: "Symptom" },
            { value: "intermediate_factor", label: "Intermediate Factor" },
            { value: "structural_driver_candidate", label: "Structural Driver" },
            { value: "root_cause_hypothesis", label: "Root Cause Hypothesis" },
            { value: "validated_causal_factor", label: "Validated Causal Factor" },
          ]}
        />
      </div>

      {candidates.length === 0 ? (
        <EmptyState title="No root cause candidates" description="No candidates matched the selected filter." />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {candidates.map((c, idx) => (
            <Card key={String(c.candidate_id || idx)}>
              <CardHeader className="flex flex-row items-start justify-between gap-2">
                <div>
                  <CardTitle>{String(c.factor_name || "Unnamed Factor")}</CardTitle>
                  <CardDescription>
                    Rank #{String(c.rank_order ?? idx + 1)} • Role: {String(c.factor_role || "unknown")}
                  </CardDescription>
                </div>
                <Badge variant={c.validation_status === "approved" ? "success" : "warning"}>
                  {String(c.validation_status || "unvalidated")}
                </Badge>
              </CardHeader>
              <CardContent className="space-y-2 text-sm">
                <p className="text-[var(--pm-text-muted)]">{String(c.classification_rationale || "No rationale provided.")}</p>
                <p className="text-xs font-mono">
                  Composite score: {String(c.composite_rank_score ?? "—")}
                </p>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
