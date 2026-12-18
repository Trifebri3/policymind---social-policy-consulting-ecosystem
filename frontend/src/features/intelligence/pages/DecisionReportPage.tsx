import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Download, RotateCcw, X } from "lucide-react";
import { useOutletContext, useSearchParams } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Alert, Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/input";
import { canPerformAction } from "@/lib/permissions";
import { intelligenceService } from "@/services/intelligence-service";
import { useAuthStore } from "@/stores/auth-store";
import { useUiStore } from "@/stores/ui-store";
import type { OrchestrationRunResponse } from "@/types/intelligence";

export function DecisionReportPage() {
  const { run } = useOutletContext<{ run: OrchestrationRunResponse }>();
  const user = useAuthStore((s) => s.user);
  const addToast = useUiStore((s) => s.addToast);
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();
  const reportId = searchParams.get("reportId");
  const [reviewComments, setReviewComments] = useState("");
  const canReview = canPerformAction(user, "reports:review") || canPerformAction(user, "reports.export");

  const reportQuery = useQuery({
    queryKey: ["decision-report", reportId],
    queryFn: ({ signal }) => intelligenceService.getReport(reportId!, signal),
    enabled: Boolean(reportId),
  });

  const versionsQuery = useQuery({
    queryKey: ["decision-report-versions", reportId],
    queryFn: ({ signal }) => intelligenceService.getReportVersions(reportId!, signal),
    enabled: Boolean(reportId),
  });

  const reviewMut = useMutation({
    mutationFn: (decision: "approve" | "reject" | "request_revision") =>
      intelligenceService.reviewReport(reportId!, decision, user?.email || "reviewer", reviewComments),
    onSuccess: (_, decision) => {
      setReviewComments("");
      queryClient.invalidateQueries({ queryKey: ["decision-report", reportId] });
      queryClient.invalidateQueries({ queryKey: ["decision-report-versions", reportId] });
      addToast({ title: `Report ${decision} recorded`, variant: "success" });
    },
  });

  if (!reportId) {
    return (
      <EmptyState
        title="No Decision Report selected"
        description="Return to the Overview tab and click 'Synthesize & Generate Report' to create a versioned Decision Report."
      />
    );
  }
  if (reportQuery.isLoading) return <LoadingState message="Loading Decision Report..." />;
  if (reportQuery.isError || !reportQuery.data) {
    return <ErrorState description="Failed to load Decision Report." onRetry={() => reportQuery.refetch()} />;
  }

  const report = reportQuery.data;
  const sections = (report.sections as Array<Record<string, unknown>>) || [];
  const evidenceBundle = (report.evidence_bundle as Array<Record<string, unknown>>) || [];
  const versions = (versionsQuery.data as Array<Record<string, unknown>>) || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-[var(--pm-text)]">{String(report.title)}</h2>
          <p className="text-xs text-[var(--pm-text-muted)]">
            Report ID: {report.report_id} • Version v{report.report_version} • Analysis: {run.run_id}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={report.review_status === "approved" ? "success" : "warning"}>
            {report.review_status}
          </Badge>
          <a href={intelligenceService.getExportUrl(report.report_id, "pdf")} target="_blank" rel="noreferrer">
            <Button size="sm" variant="outline">
              <Download className="h-4 w-4" />
              Export PDF
            </Button>
          </a>
          <a href={intelligenceService.getExportUrl(report.report_id, "docx")} target="_blank" rel="noreferrer">
            <Button size="sm" variant="outline">
              <Download className="h-4 w-4" />
              Export DOCX
            </Button>
          </a>
        </div>
      </div>

      <Alert variant="info">
        This report separates grounded findings, unvalidated hypotheses, model assumptions, and explainable
        recommendations.
      </Alert>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <div className="lg:col-span-1 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Table of Contents</CardTitle>
              <CardDescription>Versions: {versions.length || 1}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-1 text-xs">
              {sections.map((s, i) => (
                <a
                  key={i}
                  href={`#sec-${i}`}
                  className="block py-1 text-[var(--pm-primary)] hover:underline truncate"
                >
                  {i + 1}. {String(s.title || "Section")}
                </a>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Version History</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-xs">
              {versions.map((v, i) => (
                <div key={i} className="border-b border-[var(--pm-border)] pb-1.5">
                  <span className="font-semibold">v{String(v.version_number)}</span> •{" "}
                  <span className="text-[var(--pm-text-muted)]">{String(v.change_summary || "")}</span>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>

        <div className="lg:col-span-3 space-y-4">
          {sections.map((s, i) => (
            <Card key={i} id={`sec-${i}`}>
              <CardHeader>
                <CardTitle className="text-base">{String(s.title || `Section ${i + 1}`)}</CardTitle>
              </CardHeader>
              <CardContent className="text-sm text-[var(--pm-text)] whitespace-pre-wrap">
                {String(s.content || "")}
              </CardContent>
            </Card>
          ))}

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Evidence & Citation Integrity ({evidenceBundle.length})</CardTitle>
              <CardDescription>Traceable source quotations and validation statuses</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2 text-xs">
              {evidenceBundle.length === 0 ? (
                <p className="text-[var(--pm-text-muted)]">No direct evidence citations attached to this report.</p>
              ) : (
                evidenceBundle.map((e, idx) => (
                  <div key={idx} className="rounded border border-[var(--pm-border)] p-2.5 space-y-1">
                    <div className="flex justify-between">
                      <span className="font-mono font-semibold">{String(e.evidence_id)} • {String(e.document_id)}</span>
                      <Badge variant={e.is_synthetic ? "warning" : "default"}>
                        {e.is_synthetic ? "synthetic" : String(e.validation_status || "unvalidated")}
                      </Badge>
                    </div>
                    <p className="text-[var(--pm-text)]">&ldquo;{String(e.quote_text || "")}&rdquo;</p>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          {canReview && (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Institutional Review Decision</CardTitle>
                <CardDescription>Requesting revision preserves prior versions and creates a new version</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <Textarea
                  label="Review Comments"
                  placeholder="Enter review notes or revision requests..."
                  value={reviewComments}
                  onChange={(e) => setReviewComments(e.target.value)}
                />
                <div className="flex flex-wrap gap-2">
                  <Button size="sm" loading={reviewMut.isPending} onClick={() => reviewMut.mutate("approve")}>
                    <Check className="h-4 w-4" />
                    Approve Report
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    loading={reviewMut.isPending}
                    onClick={() => reviewMut.mutate("request_revision")}
                  >
                    <RotateCcw className="h-4 w-4" />
                    Request Revision
                  </Button>
                  <Button
                    size="sm"
                    variant="destructive"
                    loading={reviewMut.isPending}
                    onClick={() => reviewMut.mutate("reject")}
                  >
                    <X className="h-4 w-4" />
                    Reject
                  </Button>
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
