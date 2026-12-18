import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "@/app/router";
import { intelligenceService } from "@/services/intelligence-service";
import { useAuthStore } from "@/stores/auth-store";
import type { UserProfile } from "@/types/auth";

const reviewerUser: UserProfile = {
  id: "U-10D",
  email: "reviewer@bappeda.go.id",
  full_name: "Lead Reviewer",
  roles: ["reviewer"],
  permissions: ["*"],
  organization: { id: "ORG-1", name: "Bappeda Jabar", tenant_id: "default_tenant" },
  auth_source: "dev_adapter",
};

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
  useAuthStore.setState({ user: reviewerUser, isRestoring: false, sessionExpired: false });
  vi.restoreAllMocks();
});

describe("Sprint 10D — Report Archive, Citations, Versioning & Review", () => {
  it("renders Decision Reports archive from GET /api/v1/reports", async () => {
    vi.spyOn(intelligenceService, "listReports").mockResolvedValue({
      items: [
        {
          report_id: "RPT-10D-01",
          synthesis_id: "SYN-10D-01",
          workflow_run_id: "RUN-10D-01",
          title: "Laporan Ketahanan Pangan 10D",
          report_version: 2,
          review_status: "approved",
          created_at: new Date().toISOString(),
        },
      ],
      total: 1,
      page: 1,
      page_size: 20,
    });

    renderApp("/app/reports");
    expect(await screen.findByText("Laporan Ketahanan Pangan 10D")).toBeInTheDocument();
    expect(screen.getByText("v2")).toBeInTheDocument();
  });

  it("renders evidence citations, version history, and submits report approval", async () => {
    vi.spyOn(intelligenceService, "getAnalysis").mockResolvedValue({
      run_id: "RUN-10D-01",
      status: "completed",
      current_step: "evaluation_agent",
      approval_status: "not_required",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      state: {
        run_id: "RUN-10D-01",
        tenant_id: "default_tenant",
        project_id: "default_project",
        workflow_version: "orch-langgraph-8a-v1.0",
        problem_statement: "Ketahanan pangan",
        domains: ["food_security"],
        status: "completed",
        current_step: "evaluation_agent",
        completed_nodes: [],
        failed_nodes: [],
        blocked_nodes: [],
        pending_reviews: [],
        errors: [],
        evidence_validation_warnings: [],
      },
    });
    vi.spyOn(intelligenceService, "getReport").mockResolvedValue({
      report_id: "RPT-10D-01",
      title: "Laporan Ketahanan Pangan 10D",
      report_version: 1,
      review_status: "pending_review",
      sections: [{ title: "Executive Summary", content: "Ringkasan." }],
      evidence_bundle: [
        {
          evidence_id: "EVD-10D",
          document_id: "DOC-10D",
          quote_text: "Irigasi tersier meningkatkan hasil panen.",
          validation_status: "approved",
          is_synthetic: false,
        },
      ],
    });
    vi.spyOn(intelligenceService, "getReportVersions").mockResolvedValue([
      { version_number: 1, change_summary: "Initial generated report." },
    ]);
    const revSpy = vi.spyOn(intelligenceService, "reviewReport").mockResolvedValue({ decision: "approve" });

    renderApp("/app/intelligence/RUN-10D-01/report?reportId=RPT-10D-01");
    expect(await screen.findByText(/evidence & citation integrity/i)).toBeInTheDocument();
    expect(screen.getByText(/irigasi tersier meningkatkan hasil panen/i)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /approve report/i }));
    await waitFor(() =>
      expect(revSpy).toHaveBeenCalledWith("RPT-10D-01", "approve", "reviewer@bappeda.go.id", "")
    );
  });
});
