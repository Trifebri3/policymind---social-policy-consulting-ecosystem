import { useQuery } from "@tanstack/react-query";
import { NavLink, Outlet, useParams } from "react-router-dom";
import { ErrorState, LoadingState } from "@/components/feedback/states";
import { Alert, Badge } from "@/components/ui/card";
import { useTranslation } from "@/lib/i18n";
import { cn } from "@/lib/utils";
import { intelligenceService } from "@/services/intelligence-service";

const ANALYSIS_TABS = [
  { key: "overview", id: "Ringkasan", en: "Overview" },
  { key: "problem", id: "Definisi Masalah", en: "Problem Definition" },
  { key: "processing", id: "Pantau Proses", en: "Workflow Monitor" },
  { key: "findings", id: "Temuan NLP", en: "NLP Findings" },
  { key: "root-causes", id: "Akar Masalah", en: "Root Causes" },
  { key: "knowledge-graph", id: "Graf Pengetahuan", en: "Knowledge Graph" },
  { key: "system-thinking", id: "Peta Sebab-Akibat", en: "System Thinking" },
  { key: "policy-alignment", id: "SDGs & Kebijakan", en: "SDG & Policy" },
  { key: "interventions", id: "Intervensi", en: "Interventions" },
  { key: "program-matching", id: "Pencocokan Program", en: "Program Matching" },
  { key: "portfolio", id: "Portofolio", en: "Portfolio" },
  { key: "report", id: "Laporan Keputusan", en: "Decision Report" },
];

export function AnalysisLayout() {
  const { analysisId = "" } = useParams();
  const { bi } = useTranslation();

  const analysisQuery = useQuery({
    queryKey: ["analysis", analysisId],
    queryFn: ({ signal }) => intelligenceService.getAnalysis(analysisId, signal),
    enabled: Boolean(analysisId),
  });

  if (analysisQuery.isLoading) return <LoadingState message="Loading analysis workspace..." />;
  if (analysisQuery.isError || !analysisQuery.data) {
    return (
      <ErrorState
        title="Analysis Unavailable"
        description={`Could not load analysis '${analysisId}'. Verify permissions or backend connectivity.`}
        onRetry={() => analysisQuery.refetch()}
      />
    );
  }

  const run = analysisQuery.data;

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-[var(--pm-border)] pb-4">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className="font-mono text-xs text-[var(--pm-text-muted)]">{run.run_id}</span>
            <Badge variant={run.status === "completed" ? "success" : run.status === "failed" ? "danger" : "warning"}>
              {run.status}
            </Badge>
            <Badge variant="default">Review: {run.approval_status}</Badge>
          </div>
          <h1 className="mt-1 text-xl font-semibold text-[var(--pm-text)] truncate">
            {run.state.problem_statement}
          </h1>
          <p className="text-xs text-[var(--pm-text-muted)]">
            {run.state.regency || run.state.province || run.state.country || "Indonesia"} • Domains:{" "}
            {run.state.domains.join(", ") || "general"}
          </p>
        </div>
      </div>

      {run.status === "completed" && run.approval_status !== "approved" && (
        <Alert variant="info">
          {bi(
            "Status proses Selesai berarti perhitungan teknis selesai, bukan berarti sudah Disetujui. Peninjau tetap harus memeriksa bukti dan hipotesis sebelum dipakai sebagai kebijakan.",
            "Technical workflow status is Completed, which does not mean Approved. Reviewers must inspect evidence and hypotheses before institutional adoption."
          )}
        </Alert>
      )}

      <div className="flex gap-1.5 overflow-x-auto pb-2 border-b border-[var(--pm-border)]">
        {ANALYSIS_TABS.map((t) => (
          <NavLink
            key={t.key}
            to={`/app/intelligence/${analysisId}/${t.key}`}
            className={({ isActive }) =>
              cn(
                "whitespace-nowrap rounded-[var(--pm-radius-md)] px-3 py-1.5 text-xs font-medium transition-colors",
                isActive
                  ? "bg-[var(--pm-primary)] text-white"
                  : "bg-[var(--pm-surface)] border border-[var(--pm-border)] text-[var(--pm-text)] hover:bg-[var(--pm-secondary)]"
              )
            }
          >
            {bi(t.id, t.en)}
          </NavLink>
        ))}
      </div>

      <Outlet context={{ run }} />
    </div>
  );
}
