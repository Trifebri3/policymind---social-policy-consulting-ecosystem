import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, FileBarChart2, RefreshCw, RotateCcw, X, XCircle } from "lucide-react";
import { useNavigate, useOutletContext } from "react-router-dom";
import { ConnectionIndicator } from "@/components/feedback/ConnectionIndicator";
import { Button } from "@/components/ui/button";
import { Alert, Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useWorkflowMonitor } from "@/hooks/use-workflow-monitor";
import { intelligenceService } from "@/services/intelligence-service";
import { useAuthStore } from "@/stores/auth-store";
import { useUiStore } from "@/stores/ui-store";
import type { OrchestrationRunResponse } from "@/types/intelligence";

export function AnalysisOverviewPage() {
  const { run } = useOutletContext<{ run: OrchestrationRunResponse }>();
  const user = useAuthStore((s) => s.user);
  const addToast = useUiStore((s) => s.addToast);
  const navigate = useNavigate();

  const synthMutation = useMutation({
    mutationFn: () =>
      intelligenceService.synthesizeAndGenerateReport(
        run.run_id,
        user?.organization.tenant_id || run.state.tenant_id
      ),
    onSuccess: (res) => {
      addToast({ title: "Decision Report generated", variant: "success" });
      navigate(`/app/intelligence/${run.run_id}/report?reportId=${res.report.report_id}`);
    },
  });

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
      <Card className="lg:col-span-2">
        <CardHeader>
          <CardTitle>Analysis Summary & Linked Modules</CardTitle>
          <CardDescription>Orchestrated artifacts produced for {run.run_id}</CardDescription>
        </CardHeader>
        <CardContent className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
          <ArtifactTile label="Root Cause Analysis" id={run.state.root_cause_analysis_id} />
          <ArtifactTile label="System Thinking" id={run.state.system_thinking_analysis_id} />
          <ArtifactTile label="SDG & Policy Alignment" id={run.state.alignment_analysis_id} />
          <ArtifactTile label="Intervention Design" id={run.state.intervention_analysis_id} />
          <ArtifactTile label="Program Matching" id={run.state.program_match_analysis_id} />
          <ArtifactTile label="Portfolio Optimization" id={run.state.portfolio_analysis_id} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Decision Synthesis</CardTitle>
          <CardDescription>Generate Sprint 8B Synthesis & Report</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-xs text-[var(--pm-text-muted)]">
            Completed nodes: {run.state.completed_nodes.length} • Failed: {run.state.failed_nodes.length}
          </p>
          <Button
            className="w-full"
            loading={synthMutation.isPending}
            onClick={() => synthMutation.mutate()}
          >
            <FileBarChart2 className="h-4 w-4" />
            Synthesize & Generate Report
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}

export function AnalysisProblemPage() {
  const { run } = useOutletContext<{ run: OrchestrationRunResponse }>();
  return (
    <Card>
      <CardHeader>
        <CardTitle>Problem Definition</CardTitle>
        <CardDescription>Immutable problem scope for {run.run_id}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <p><strong>Problem Statement:</strong> {run.state.problem_statement}</p>
        <p><strong>Geography:</strong> {run.state.regency || run.state.province || run.state.country}</p>
        <p><strong>Domains:</strong> {run.state.domains.join(", ") || "—"}</p>
        <p><strong>Budget Cap:</strong> {run.state.budget ?? "Not specified"}</p>
      </CardContent>
    </Card>
  );
}

export function AnalysisProcessingPage() {
  const { run } = useOutletContext<{ run: OrchestrationRunResponse }>();
  const user = useAuthStore((s) => s.user);
  const addToast = useUiStore((s) => s.addToast);
  const queryClient = useQueryClient();

  const statusQuery = useQuery({
    queryKey: ["analysis-status", run.run_id],
    queryFn: ({ signal }) => intelligenceService.getWorkflowStatus(run.run_id, signal),
    refetchInterval: run.status === "running" ? 3000 : false,
  });

  const monitor = useWorkflowMonitor(run.run_id);

  const cancelMut = useMutation({
    mutationFn: () => intelligenceService.cancelAnalysis(run.run_id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["analysis", run.run_id] }),
  });

  const retryMut = useMutation({
    mutationFn: () => intelligenceService.retryAnalysis(run.run_id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["analysis", run.run_id] });
      addToast({ title: "Workflow recovered from checkpoint", variant: "success" });
    },
  });

  const approvalMut = useMutation({
    mutationFn: (decision: "approved" | "rejected") =>
      intelligenceService.submitWorkflowApproval(run.run_id, decision, user?.email || "reviewer"),
    onSuccess: (_, decision) => {
      queryClient.invalidateQueries({ queryKey: ["analysis", run.run_id] });
      addToast({ title: `Workflow ${decision}`, variant: decision === "approved" ? "success" : "info" });
    },
  });

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <div>
          <CardTitle>Workflow Execution Monitor</CardTitle>
          <CardDescription>
            Current Step: {String(statusQuery.data?.current_step || run.current_step)} • Version:{" "}
            {run.state.workflow_version}
          </CardDescription>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <ConnectionIndicator state={monitor.connectionState} />
          <Button size="sm" variant="outline" onClick={() => { statusQuery.refetch(); monitor.refetch(); }}>
            <RefreshCw className="h-4 w-4" />
            Refresh
          </Button>
          {(run.status === "failed" || run.status === "partially_completed" || run.status === "cancelled") && (
            <Button size="sm" variant="secondary" loading={retryMut.isPending} onClick={() => retryMut.mutate()}>
              <RotateCcw className="h-4 w-4" />
              Retry From Checkpoint
            </Button>
          )}
          {run.status === "running" && (
            <Button size="sm" variant="destructive" onClick={() => cancelMut.mutate()}>
              <XCircle className="h-4 w-4" />
              Cancel
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {run.status === "awaiting_human_approval" && (
          <Alert variant="warning" title="Human-in-the-Loop Checkpoint">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <span>This workflow is paused awaiting authorized human review before completing synthesis.</span>
              <div className="flex gap-2">
                <Button size="sm" loading={approvalMut.isPending} onClick={() => approvalMut.mutate("approved")}>
                  <Check className="h-4 w-4" />
                  Approve & Complete
                </Button>
                <Button
                  size="sm"
                  variant="destructive"
                  loading={approvalMut.isPending}
                  onClick={() => approvalMut.mutate("rejected")}
                >
                  <X className="h-4 w-4" />
                  Reject
                </Button>
              </div>
            </div>
          </Alert>
        )}
        <div className="flex flex-wrap gap-2">
          {run.state.completed_nodes.map((n) => (
            <Badge key={n} variant="success">{n}</Badge>
          ))}
          {run.state.failed_nodes.map((n) => (
            <Badge key={n} variant="danger">{n} (failed)</Badge>
          ))}
          {run.state.blocked_nodes.map((n) => (
            <Badge key={n} variant="warning">{n} (blocked)</Badge>
          ))}
        </div>
        {run.state.evidence_validation_warnings.length > 0 && (
          <div className="text-xs text-[var(--pm-warning)] space-y-1">
            {run.state.evidence_validation_warnings.map((w, i) => (
              <p key={i}>• {w}</p>
            ))}
          </div>
        )}
        {monitor.data && monitor.data.executions.length > 0 && (
          <div className="pt-3 border-t border-[var(--pm-border)] space-y-2">
            <p className="text-xs font-semibold text-[var(--pm-text-muted)]">
              Agent Execution Timeline (Event Seq #{monitor.data.last_event_sequence})
            </p>
            <div className="space-y-1.5">
              {monitor.data.executions.map((ex) => (
                <div
                  key={ex.log_id}
                  className="flex items-center justify-between text-xs rounded border border-[var(--pm-border)] px-3 py-1.5"
                >
                  <span className="font-mono font-medium">{ex.agent_name}</span>
                  <div className="flex items-center gap-2">
                    <span className="text-[var(--pm-text-muted)]">{ex.duration_ms} ms</span>
                    <Badge variant={ex.status === "completed" ? "success" : "danger"}>{ex.status}</Badge>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function ArtifactTile({ label, id }: { label: string; id?: string | null }) {
  return (
    <div className="rounded-[var(--pm-radius-md)] border border-[var(--pm-border)] p-3">
      <p className="text-xs text-[var(--pm-text-muted)]">{label}</p>
      <p className="mt-1 font-mono text-xs font-semibold text-[var(--pm-text)]">{id || "Not generated"}</p>
    </div>
  );
}
