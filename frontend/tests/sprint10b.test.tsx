import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "@/app/router";
import { intelligenceService } from "@/services/intelligence-service";
import { useAuthStore } from "@/stores/auth-store";
import type { UserProfile } from "@/types/auth";
import type { OrchestrationRunResponse } from "@/types/intelligence";

const analyst: UserProfile = {
  id: "U-10B",
  email: "analyst@bappeda.go.id",
  full_name: "Analyst",
  roles: ["researcher_analyst"],
  permissions: ["*"],
  organization: { id: "ORG-1", name: "Bappeda Jabar", tenant_id: "default_tenant" },
  auth_source: "dev_adapter",
};

function makeRun(status: string): OrchestrationRunResponse {
  return {
    run_id: "RUN-10B",
    status,
    current_step: "root_cause_agent",
    approval_status: status === "awaiting_human_approval" ? "pending" : "not_required",
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    state: {
      run_id: "RUN-10B",
      tenant_id: "default_tenant",
      project_id: "default_project",
      workflow_version: "orch-langgraph-8a-v1.0",
      problem_statement: "Kerentanan pangan pedesaan",
      domains: ["food_security"],
      status,
      current_step: "root_cause_agent",
      completed_nodes: ["research_agent"],
      failed_nodes: status === "failed" ? ["root_cause_agent"] : [],
      blocked_nodes: [],
      pending_reviews: [],
      errors: [],
      evidence_validation_warnings: [],
    },
  };
}

function renderApp(route: string) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <MemoryRouter initialEntries={[route]}>
      <QueryClientProvider client={qc}>
        <AppRoutes />
      </QueryClientProvider>
    </MemoryRouter>
  );
}

beforeEach(() => {
  useAuthStore.setState({ user: analyst, isRestoring: false, sessionExpired: false });
  vi.restoreAllMocks();
});

describe("Sprint 10B — End-to-End Workflow Recovery & Human Approval", () => {
  it("triggers checkpoint retry when workflow is failed", async () => {
    vi.spyOn(intelligenceService, "getAnalysis").mockResolvedValue(makeRun("failed"));
    vi.spyOn(intelligenceService, "getWorkflowStatus").mockResolvedValue({ current_step: "root_cause_agent" });
    const retrySpy = vi.spyOn(intelligenceService, "retryAnalysis").mockResolvedValue(makeRun("completed"));

    renderApp("/app/intelligence/RUN-10B/processing");
    await userEvent.click(await screen.findByRole("button", { name: /retry from checkpoint/i }));
    await waitFor(() => expect(retrySpy).toHaveBeenCalledWith("RUN-10B"));
  });

  it("submits human approval when workflow is awaiting_human_approval", async () => {
    vi.spyOn(intelligenceService, "getAnalysis").mockResolvedValue(makeRun("awaiting_human_approval"));
    vi.spyOn(intelligenceService, "getWorkflowStatus").mockResolvedValue({ current_step: "human_approval_gate" });
    const approveSpy = vi.spyOn(intelligenceService, "submitWorkflowApproval").mockResolvedValue({ decision: "approved" });

    renderApp("/app/intelligence/RUN-10B/processing");
    await userEvent.click(await screen.findByRole("button", { name: /approve & complete/i }));
    await waitFor(() => expect(approveSpy).toHaveBeenCalledWith("RUN-10B", "approved", "analyst@bappeda.go.id"));
  });
});
