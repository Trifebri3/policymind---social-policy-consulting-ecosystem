import { useQuery } from "@tanstack/react-query";
import { useOutletContext } from "react-router-dom";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Alert, Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { DataTable } from "@/components/ui/data-table";
import { intelligenceService } from "@/services/intelligence-service";
import type { OrchestrationRunResponse } from "@/types/intelligence";

export function ProgramMatchingPage() {
  const { run } = useOutletContext<{ run: OrchestrationRunResponse }>();
  const pmId = run.state.program_match_analysis_id;

  const query = useQuery({
    queryKey: ["program-matching", pmId],
    queryFn: ({ signal }) => intelligenceService.getProgramMatchAnalysis(pmId!, signal),
    enabled: Boolean(pmId),
  });

  if (!pmId) return <EmptyState title="No Program Matching" description="Not generated for this workflow run." />;
  if (query.isLoading) return <LoadingState message="Loading matched programs..." />;
  if (query.isError) return <ErrorState description="Failed to load Program Matching." />;

  const matches = (query.data?.matches as Array<Record<string, unknown>>) || [];

  return (
    <div className="space-y-4">
      <Alert variant="info">
        Contribution estimates distinguish measured program evaluations from expert assumptions and model estimates.
      </Alert>
      <DataTable
        rows={matches}
        columns={[
          { key: "name", header: "Program", render: (r) => String(r.program_name || r.program_id || "") },
          { key: "score", header: "Match Score", render: (r) => String(r.overall_match_score ?? "—") },
          { key: "status", header: "Program Status", render: (r) => <Badge>{String(r.program_status || "unknown")}</Badge> },
          { key: "basis", header: "Contribution Basis", render: (r) => String(r.assessment_method || "unassessed") },
        ]}
      />
    </div>
  );
}

export function PortfolioOptimizationPage() {
  const { run } = useOutletContext<{ run: OrchestrationRunResponse }>();
  const portId = run.state.portfolio_analysis_id;

  const query = useQuery({
    queryKey: ["portfolio", portId],
    queryFn: ({ signal }) => intelligenceService.getPortfolioAnalysis(portId!, signal),
    enabled: Boolean(portId),
  });

  if (!portId) return <EmptyState title="No Portfolio Optimization" description="Not generated for this workflow run." />;
  if (query.isLoading) return <LoadingState message="Loading portfolio optimization..." />;
  if (query.isError) return <ErrorState description="Failed to load Portfolio Optimization." />;

  const solution = (query.data?.baseline_solution as Record<string, unknown>) || {};
  const solverStatus = String(solution.solver_status || "unknown");
  const selected = (solution.selected_programs as Array<Record<string, unknown>>) || [];
  const coverage = (solution.issue_coverage as Record<string, number>) || {};
  const chartData = Object.entries(coverage).map(([issue, cov]) => ({
    issue,
    coverage: Number((cov * 100).toFixed(1)),
  }));

  return (
    <div className="space-y-4">
      <Alert variant={solverStatus === "optimal" ? "success" : "warning"}>
        CP-SAT Solver Status: <strong>{solverStatus}</strong> • Objective Value:{" "}
        <strong>{String(solution.objective_value ?? "—")}</strong>. Only solutions with status{" "}
        <code>optimal</code> represent mathematically optimal coverage under the modeled constraints.
      </Alert>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card>
          <CardHeader>
            <CardTitle>Selected Programs ({selected.length})</CardTitle>
            <CardDescription>Total Cost: {String(solution.total_cost ?? "—")}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            {selected.map((p, i) => (
              <div key={i} className="flex justify-between border-b border-[var(--pm-border)] pb-2">
                <span>{String(p.program_name || p.program_id)}</span>
                <span className="font-mono text-xs">Cost: {String(p.cost ?? "—")}</span>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Issue Coverage (%)</CardTitle>
            <CardDescription>Capped weighted coverage per issue</CardDescription>
          </CardHeader>
          <CardContent className="h-64">
            {chartData.length === 0 ? (
              <EmptyState title="No coverage data" description="No issue coverage breakdown returned." />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <XAxis dataKey="issue" fontSize={11} />
                  <YAxis domain={[0, 100]} fontSize={11} />
                  <Tooltip />
                  <Bar dataKey="coverage" fill="#123C35" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
