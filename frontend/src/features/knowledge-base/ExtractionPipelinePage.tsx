import { useQuery } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Alert, Badge } from "@/components/ui/card";
import { DataTable } from "@/components/ui/data-table";
import { useTranslation } from "@/lib/i18n";
import { knowledgeService } from "@/services/knowledge-service";
import type { ExtractionJobItem } from "@/types/workspace";

export function ExtractionPipelinePage() {
  const { bi } = useTranslation();
  const jobsQuery = useQuery({
    queryKey: ["extraction", "jobs"],
    queryFn: ({ signal }) => knowledgeService.listExtractionJobs(signal),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Alur Ekstraksi Data", "Extraction Pipeline")}</h1>
          <p className="text-sm text-[var(--pm-text-muted)]">
            {bi("Pantau proses ekstraksi teks dokumen, pemecahan paragraf, dan kandidat temuan NLP", "Monitor document text extraction, chunking, and NLP candidate generation")}
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={() => jobsQuery.refetch()} loading={jobsQuery.isFetching}>
          <RefreshCw className="h-4 w-4" />
          {bi("Muat Ulang Status", "Refresh Status")}
        </Button>
      </div>

      <Alert variant="info" title={bi("Ekstraksi Selesai ≠ Pengetahuan Terpercaya", "Completed Extraction ≠ Approved Knowledge")}>
        {bi(
          "Status Selesai berarti ekstraksi teks berhasil secara teknis. Semua item tetap berstatus belum tervalidasi hingga ditinjau di Tinjau & Verifikasi Bukti.",
          "A Completed extraction status means technical text extraction succeeded. All extracted items remain unvalidated until reviewed in Knowledge Review."
        )}
      </Alert>

      {jobsQuery.isLoading ? (
        <LoadingState message={bi("Memuat status ekstraksi...", "Loading extraction pipeline status...")} />
      ) : jobsQuery.isError ? (
        <ErrorState description={bi("Gagal memuat status ekstraksi.", "Unable to load extraction status.")} onRetry={() => jobsQuery.refetch()} />
      ) : (jobsQuery.data?.items.length ?? 0) === 0 ? (
        <EmptyState
          title={bi("Belum ada proses ekstraksi", "No extraction jobs yet")}
          description={bi("Unggah dokumen di Gudang Dokumen untuk memulai proses ekstraksi.", "Upload documents in the Document Repository to trigger extraction.")}
        />
      ) : (
        <DataTable<ExtractionJobItem>
          rows={jobsQuery.data?.items || []}
          columns={[
            { key: "job", header: "Job ID", render: (j) => <span className="font-mono text-xs">{j.job_id}</span> },
            { key: "doc", header: "Document", render: (j) => j.document_name },
            { key: "stage", header: "Stage", render: (j) => j.stage },
            {
              key: "status",
              header: "Status",
              render: (j) => (
                <Badge
                  variant={
                    j.status === "completed"
                      ? "success"
                      : j.status === "failed"
                      ? "danger"
                      : "warning"
                  }
                >
                  {j.status}
                </Badge>
              ),
            },
            {
              key: "notes",
              header: "Notes / Warnings",
              render: (j) => j.error_detail || "—",
            },
          ]}
        />
      )}
    </div>
  );
}
