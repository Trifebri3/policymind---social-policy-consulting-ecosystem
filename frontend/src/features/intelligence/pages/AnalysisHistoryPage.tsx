import { useQuery } from "@tanstack/react-query";
import { PlusCircle } from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/card";
import { DataTable } from "@/components/ui/data-table";
import { queryKeys } from "@/lib/api-client";
import { useTranslation } from "@/lib/i18n";
import { intelligenceService } from "@/services/intelligence-service";
import type { OrchestrationRunResponse } from "@/types/intelligence";

export function AnalysisHistoryPage() {
  const { bi } = useTranslation();
  const runsQuery = useQuery({
    queryKey: queryKeys.workflows(1, 20),
    queryFn: ({ signal }) => intelligenceService.listAnalyses(1, 20, signal),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Riwayat Analisis", "Analysis History")}</h1>
          <p className="text-sm text-[var(--pm-text-muted)]">
            {bi("Daftar analisis multi-agen yang dapat diaudit dan ditelusuri sumber buktinya", "Auditable multi-agent workflow runs from Sprint 8A Orchestration")}
          </p>
        </div>
        <Link to="/app/intelligence/new">
          <Button size="sm">
            <PlusCircle className="h-4 w-4" />
            {bi("Analisis Baru", "New Analysis")}
          </Button>
        </Link>
      </div>

      {runsQuery.isLoading ? (
        <LoadingState message={bi("Memuat riwayat analisis...", "Loading analysis history...")} />
      ) : runsQuery.isError ? (
        <ErrorState description={bi("Gagal memuat daftar analisis dari /api/v1/workflows/analyses.", "Unable to load analyses from /api/v1/workflows/analyses.")} onRetry={() => runsQuery.refetch()} />
      ) : (runsQuery.data?.items.length ?? 0) === 0 ? (
        <EmptyState
          title={bi("Belum ada analisis keputusan", "No decision analyses yet")}
          description={bi("Buat definisi masalah baru untuk memulai analisis multi-agen pertama Anda.", "Create a structured problem definition to launch your first multi-agent analysis.")}
        />
      ) : (
        <DataTable<OrchestrationRunResponse>
          rows={runsQuery.data?.items || []}
          columns={[
            {
              key: "id",
              header: "Run ID",
              render: (r) => (
                <Link
                  to={`/app/intelligence/${r.run_id}/overview`}
                  className="font-mono text-xs font-semibold text-[var(--pm-primary)] hover:underline"
                >
                  {r.run_id}
                </Link>
              ),
            },
            {
              key: "problem",
              header: "Problem Statement",
              render: (r) => <span className="line-clamp-1 max-w-md">{r.state.problem_statement}</span>,
            },
            {
              key: "status",
              header: "Workflow Status",
              render: (r) => (
                <Badge variant={r.status === "completed" ? "success" : r.status === "failed" ? "danger" : "warning"}>
                  {r.status}
                </Badge>
              ),
            },
            {
              key: "approval",
              header: "Review",
              render: (r) => <Badge>{r.approval_status}</Badge>,
            },
            {
              key: "open",
              header: "Workspace",
              render: (r) => (
                <Link to={`/app/intelligence/${r.run_id}/overview`}>
                  <Button size="sm" variant="outline">Open</Button>
                </Link>
              ),
            },
          ]}
        />
      )}
    </div>
  );
}
