import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";

export interface WorkflowSnapshot {
  run_id: string;
  tenant_id: string;
  status: string;
  current_step: string;
  approval_status: string;
  pending_review: boolean;
  completed_stages_count: number;
  failed_stages_count: number;
  last_event_sequence: number;
  available_actions: string[];
  executions: Array<{
    log_id: string;
    agent_name: string;
    step_order: number;
    status: string;
    retry_count: number;
    duration_ms: number;
    notes: string;
  }>;
  events: Array<{
    event_id: string;
    event_type: string;
    sequence: number;
    agent_id?: string | null;
    occurred_at: string;
    payload: Record<string, unknown>;
  }>;
  safe_error_summary: string[];
}

export function useWorkflowMonitor(analysisId: string, enabled = true) {
  const query = useQuery({
    queryKey: ["workflow-snapshot", analysisId],
    queryFn: async ({ signal }) => {
      const resp = await apiClient.get<WorkflowSnapshot>(`/workflows/analyses/${analysisId}/snapshot`, { signal });
      return resp.data;
    },
    enabled: Boolean(analysisId) && enabled,
    refetchInterval: (q) => (q.state.data?.status === "running" ? 3000 : false),
  });

  const connectionState: "connected" | "reconnecting" | "disconnected" = query.isError
    ? "disconnected"
    : query.isFetching
    ? "reconnecting"
    : "connected";

  return { ...query, connectionState };
}
