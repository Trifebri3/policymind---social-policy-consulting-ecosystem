import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, Eye } from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/card";
import { DataTable, Pagination } from "@/components/ui/data-table";
import { useTranslation } from "@/lib/i18n";
import { intelligenceService } from "@/services/intelligence-service";

interface ReportSummaryRow {
  report_id: string;
  synthesis_id: string;
  workflow_run_id: string;
  title: string;
  report_version: number;
  review_status: string;
  created_at: string;
}

export function ReportsArchivePage() {
  const [page, setPage] = useState(1);
  const { bi } = useTranslation();

  const query = useQuery({
    queryKey: ["reports", "archive", page],
    queryFn: ({ signal }) => intelligenceService.listReports(page, 20, signal),
  });

  const totalPages = query.data ? Math.max(1, Math.ceil(query.data.total / query.data.page_size)) : 1;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Laporan Keputusan", "Decision Reports")}</h1>
        <p className="text-sm text-[var(--pm-text-muted)]">
          {bi("Laporan Kebijakan berbasis bukti yang terstruktur, berversi, dan siap diekspor", "Versioned, evidence-traceable Policy Intelligence Reports ready for review and export")}
        </p>
      </div>

      {query.isLoading ? (
        <LoadingState message={bi("Memuat Laporan Keputusan...", "Loading Decision Reports...")} />
      ) : query.isError ? (
        <ErrorState description={bi("Gagal memuat laporan dari /api/v1/reports.", "Unable to load reports from /api/v1/reports.")} onRetry={() => query.refetch()} />
      ) : (query.data?.items.length ?? 0) === 0 ? (
        <EmptyState
          title={bi("Belum ada Laporan Keputusan", "No Decision Reports yet")}
          description={bi("Jalankan alur analisis terlebih dahulu lalu buat Laporan Keputusan dari tab Ringkasan Analisis.", "Run an analysis workflow and generate a Decision Report from the Analysis Overview tab.")}
        />
      ) : (
        <>
          <DataTable<ReportSummaryRow>
            rows={query.data?.items || []}
            columns={[
              {
                key: "title",
                header: "Report Title",
                render: (r) => (
                  <div>
                    <p className="font-medium">{r.title}</p>
                    <p className="text-xs font-mono text-[var(--pm-text-muted)]">{r.report_id}</p>
                  </div>
                ),
              },
              { key: "ver", header: "Version", render: (r) => <Badge>v{r.report_version}</Badge> },
              {
                key: "status",
                header: "Review Status",
                render: (r) => (
                  <Badge variant={r.review_status === "approved" ? "success" : "warning"}>
                    {r.review_status}
                  </Badge>
                ),
              },
              {
                key: "actions",
                header: "Actions",
                render: (r) => (
                  <div className="flex gap-1.5">
                    <Link to={`/app/intelligence/${r.workflow_run_id}/report?reportId=${r.report_id}`}>
                      <Button size="sm" variant="outline">
                        <Eye className="h-4 w-4" />
                        Open
                      </Button>
                    </Link>
                    <a href={intelligenceService.getExportUrl(r.report_id, "pdf")} target="_blank" rel="noreferrer">
                      <Button size="sm" variant="ghost">
                        <Download className="h-4 w-4" />
                        PDF
                      </Button>
                    </a>
                  </div>
                ),
              },
            ]}
          />
          <Pagination page={page} totalPages={totalPages} onPageChange={setPage} />
        </>
      )}
    </div>
  );
}
