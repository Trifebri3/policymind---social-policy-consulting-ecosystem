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

const analystUser: UserProfile = {
  id: "U-9C",
  email: "analyst@bappeda.go.id",
  full_name: "Lead Analyst",
  roles: ["researcher_analyst"],
  permissions: ["*"],
  organization: { id: "ORG-1", name: "Bappeda Jabar", tenant_id: "default_tenant" },
  auth_source: "dev_adapter",
};

const sampleRun: OrchestrationRunResponse = {
  run_id: "RUN-9C-01",
  status: "completed",
  current_step: "evaluation_agent",
  approval_status: "not_required",
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
  state: {
    run_id: "RUN-9C-01",
    tenant_id: "default_tenant",
    project_id: "default_project",
    workflow_version: "orch-langgraph-8a-v1.0",
    problem_statement: "Risiko banjir dan penurunan produktivitas pertanian",
    country: "Indonesia",
    regency: "Kabupaten Tasikmalaya",
    domains: ["food_security", "climate"],
    budget: 5.0,
    status: "completed",
    current_step: "evaluation_agent",
    completed_nodes: ["research_agent", "root_cause_agent"],
    failed_nodes: [],
    blocked_nodes: [],
    pending_reviews: [],
    errors: [],
    root_cause_analysis_id: "RCA-9C-1",
    system_thinking_analysis_id: "ST-9C-1",
    alignment_analysis_id: "ALN-9C-1",
    intervention_analysis_id: "INT-9C-1",
    program_match_analysis_id: "PM-9C-1",
    portfolio_analysis_id: "PORT-9C-1",
    evidence_validation_warnings: [],
  },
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
  useAuthStore.setState({ user: analystUser, isRestoring: false, sessionExpired: false });
  vi.restoreAllMocks();
});

describe("Sprint 9C — Decision Intelligence Workspace & Analytical Visualization", () => {
  it("validates Problem Definition and starts analysis workflow", async () => {
    const spy = vi.spyOn(intelligenceService, "createAndRunAnalysis").mockResolvedValue(sampleRun);
    vi.spyOn(intelligenceService, "getAnalysis").mockResolvedValue(sampleRun);
    vi.spyOn(intelligenceService, "getWorkflowStatus").mockResolvedValue({ current_step: "evaluation_agent" });

    renderApp("/app/intelligence/new");
    await userEvent.click(screen.getByRole("button", { name: /run decision analysis/i }));
    expect(await screen.findByText(/at least 10 characters/i)).toBeInTheDocument();

    await userEvent.type(
      screen.getByLabelText(/main problem statement/i),
      "Risiko banjir dan penurunan produktivitas pertanian"
    );
    await userEvent.type(screen.getByLabelText(/geographic scope/i), "Kabupaten Tasikmalaya");
    await userEvent.type(screen.getByLabelText(/affected population/i), "Petani kecil");
    await userEvent.type(screen.getByLabelText(/analysis objectives/i), "Analisis akar masalah dan portofolio");
    await userEvent.click(screen.getByRole("button", { name: /run decision analysis/i }));

    await waitFor(() => expect(spy).toHaveBeenCalledTimes(1));
  });

  it("displays Root Cause categories and System Thinking unknown polarity", async () => {
    vi.spyOn(intelligenceService, "getAnalysis").mockResolvedValue(sampleRun);
    vi.spyOn(intelligenceService, "getRootCauseAnalysis").mockResolvedValue({
      candidates: [
        {
          candidate_id: "C1",
          factor_name: "Keterbatasan irigasi tersier",
          factor_role: "structural_driver_candidate",
          validation_status: "unvalidated",
          classification_rationale: "Didukung laporan lapangan.",
          composite_rank_score: 0.82,
        },
      ],
    });
    vi.spyOn(intelligenceService, "getSystemThinkingAnalysis").mockResolvedValue({
      variables: [{ name: "Produktivitas Padi" }],
      relationships: [{ source_variable_id: "V1", target_variable_id: "V2", polarity: "unknown", has_delay: true }],
      feedback_loops: [],
    });

    renderApp("/app/intelligence/RUN-9C-01/root-causes");
    expect(await screen.findByText(/keterbatasan irigasi tersier/i)).toBeInTheDocument();
    expect(screen.getByText(/technical workflow status is/i)).toBeInTheDocument();

    const stLinks = screen.getAllByRole("link", { name: /system thinking/i });
    await userEvent.click(stLinks[stLinks.length - 1]);
    expect(await screen.findByText(/polarity: unknown/i)).toBeInTheDocument();
  });

  it("renders Knowledge Graph empty state safely when no nodes exist", async () => {
    vi.spyOn(intelligenceService, "getAnalysis").mockResolvedValue(sampleRun);
    vi.spyOn(intelligenceService, "getGraphBounded").mockResolvedValue({ nodes: [], relationships: [] });

    renderApp("/app/intelligence/RUN-9C-01/knowledge-graph");
    expect(await screen.findByText(/knowledge graph is empty/i)).toBeInTheDocument();
  });

  it("renders Portfolio solver status and Decision Report export links", async () => {
    vi.spyOn(intelligenceService, "getAnalysis").mockResolvedValue(sampleRun);
    vi.spyOn(intelligenceService, "getPortfolioAnalysis").mockResolvedValue({
      baseline_solution: {
        solver_status: "optimal",
        objective_value: 1.65,
        total_cost: 4.5,
        selected_programs: [{ program_id: "P1", program_name: "Irigasi Desa", cost: 4.5 }],
        issue_coverage: { "ISS-1": 0.85 },
      },
    });
    vi.spyOn(intelligenceService, "getReport").mockResolvedValue({
      report_id: "RPT-9C-01",
      title: "Laporan Ketahanan Pangan",
      report_version: 1,
      review_status: "pending_review",
      sections: [{ title: "Executive Summary", content: "Ringkasan temuan." }],
    });
    vi.spyOn(intelligenceService, "getReportVersions").mockResolvedValue([{ version_number: 1 }]);

    renderApp("/app/intelligence/RUN-9C-01/portfolio");
    expect(await screen.findByText(/cp-sat solver status/i)).toBeInTheDocument();
    expect(screen.getAllByText(/optimal/i).length).toBeGreaterThanOrEqual(1);

    renderApp("/app/intelligence/RUN-9C-01/report?reportId=RPT-9C-01");
    expect(await screen.findByText(/laporan ketahanan pangan/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /export pdf/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /export docx/i })).toBeInTheDocument();
  });
});
