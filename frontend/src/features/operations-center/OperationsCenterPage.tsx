import { useQuery } from "@tanstack/react-query";
import { Activity, AlertTriangle, CheckCircle2, Clock } from "lucide-react";
import { Link } from "react-router-dom";
import { ConnectionIndicator } from "@/components/feedback/ConnectionIndicator";
import { EmptyState, ErrorState, LoadingState, Skeleton } from "@/components/feedback/states";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { DataTable } from "@/components/ui/data-table";
import { apiClient, queryKeys } from "@/lib/api-client";
import { useTranslation } from "@/lib/i18n";
import { intelligenceService } from "@/services/intelligence-service";
import type { OrchestrationRunResponse } from "@/types/intelligence";

interface MonitoringOverview {
  active_workflows: number;
  completed_workflows: number;
  failed_workflows: number;
  awaiting_review: number;
  total_workflows: number;
  total_events_recorded: number;
}

export function OperationsCenterPage() {
  const { bi } = useTranslation();
  const overviewQuery = useQuery({
    queryKey: ["monitoring", "overview"],
    queryFn: async ({ signal }) => {
      const resp = await apiClient.get<MonitoringOverview>("/monitoring/overview", { signal });
      return resp.data;
    },
    refetchInterval: 10_000,
  });

  const runsQuery = useQuery({
    queryKey: queryKeys.workflows(1, 20),
    queryFn: ({ signal }) => intelligenceService.listAnalyses(1, 20, signal),
  });

  const connState = overviewQuery.isError
    ? "disconnected"
    : overviewQuery.isFetching
    ? "reconnecting"
    : "connected";

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Pusat Operasi Analisis", "Workflow Operations Center")}</h1>
          <p className="text-sm text-[var(--pm-text-muted)]">
            {bi("Pantau status proses analisis, timeline eksekusi agen, dan antrean tinjauan manusia secara real-time", "Real-time workflow status, agent execution timeline, and human review queue")}
          </p>
        </div>
        <ConnectionIndicator state={connState} />
      </div>

      {overviewQuery.isError && (
        <ErrorState
          title={bi("Koneksi pemantauan terputus", "Monitoring stream disconnected")}
          description={bi("Tidak dapat menghubungi /api/v1/monitoring/overview.", "Could not reach /api/v1/monitoring/overview.")}
          onRetry={() => overviewQuery.refetch()}
        />
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatTile
          title={bi("Analisis Berjalan", "Active Workflows")}
          value={overviewQuery.data?.active_workflows}
          icon={Activity}
          loading={overviewQuery.isLoading}
        />
        <StatTile
          title={bi("Selesai", "Completed")}
          value={overviewQuery.data?.completed_workflows}
          icon={CheckCircle2}
          loading={overviewQuery.isLoading}
        />
        <StatTile
          title={bi("Gagal / Sebagian", "Failed / Partial")}
          value={overviewQuery.data?.failed_workflows}
          icon={AlertTriangle}
          loading={overviewQuery.isLoading}
        />
        <StatTile
          title={bi("Menunggu Tinjauan", "Awaiting Review")}
          value={overviewQuery.data?.awaiting_review}
          icon={Clock}
          loading={overviewQuery.isLoading}
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent Workflow Executions</CardTitle>
          <CardDescription>
            Recorded lifecycle events: {overviewQuery.data?.total_events_recorded ?? "—"}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {runsQuery.isLoading ? (
            <LoadingState message="Loading workflows..." />
          ) : (runsQuery.data?.items.length ?? 0) === 0 ? (
            <EmptyState title="No active workflows" description="Start a new analysis in Decision Studio." />
          ) : (
            <DataTable<OrchestrationRunResponse>
              rows={runsQuery.data?.items || []}
              columns={[
                {
                  key: "run_id",
                  header: "Workflow ID",
                  render: (r) => (
                    <Link
                      to={`/app/intelligence/${r.run_id}/processing`}
                      className="font-mono text-xs font-semibold text-[var(--pm-primary)] hover:underline"
                    >
                      {r.run_id}
                    </Link>
                  ),
                },
                {
                  key: "problem",
                  header: "Problem",
                  render: (r) => <span className="line-clamp-1 max-w-md">{r.state.problem_statement}</span>,
                },
                {
                  key: "status",
                  header: "Status",
                  render: (r) => (
                    <Badge variant={r.status === "completed" ? "success" : r.status === "failed" ? "danger" : "warning"}>
                      {r.status}
                    </Badge>
                  ),
                },
                { key: "step", header: "Current Stage", render: (r) => r.current_step },
              ]}
            />
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function StatTile({
  title,
  value,
  icon: Icon,
  loading,
}: {
  title: string;
  value: number | undefined;
  icon: typeof Activity;
  loading: boolean;
}) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-sm font-medium text-[var(--pm-text-muted)]">{title}</CardTitle>
        <Icon className="h-4 w-4 text-[var(--pm-primary)]" />
      </CardHeader>
      <CardContent>
        {loading ? <Skeleton className="h-7 w-12" /> : <p className="text-2xl font-bold">{value ?? "—"}</p>}
      </CardContent>
    </Card>
  );
}
