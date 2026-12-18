import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "@/app/router";
import { ConnectionIndicator } from "@/components/feedback/ConnectionIndicator";
import { apiClient } from "@/lib/api-client";
import { intelligenceService } from "@/services/intelligence-service";
import { useAuthStore } from "@/stores/auth-store";
import type { UserProfile } from "@/types/auth";

const analyst: UserProfile = {
  id: "U-10C",
  email: "analyst@bappeda.go.id",
  full_name: "Analyst",
  roles: ["researcher_analyst"],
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
  useAuthStore.setState({ user: analyst, isRestoring: false, sessionExpired: false });
  vi.restoreAllMocks();
});

describe("Sprint 10C — Workflow Operations Center, Connection Indicator & Timeline", () => {
  it("renders ConnectionIndicator states", () => {
    const { rerender } = render(<ConnectionIndicator state="connected" />);
    expect(screen.getByText("Connected")).toBeInTheDocument();
    rerender(<ConnectionIndicator state="reconnecting" />);
    expect(screen.getByText("Syncing")).toBeInTheDocument();
    rerender(<ConnectionIndicator state="disconnected" />);
    expect(screen.getByText("Disconnected")).toBeInTheDocument();
  });

  it("renders Workflow Operations Center with real overview metrics", async () => {
    vi.spyOn(apiClient, "get").mockResolvedValue({
      data: {
        active_workflows: 1,
        completed_workflows: 4,
        failed_workflows: 0,
        awaiting_review: 2,
        total_workflows: 7,
        total_events_recorded: 42,
      },
    });
    vi.spyOn(intelligenceService, "listAnalyses").mockResolvedValue({ items: [], total: 0 });

    renderApp("/app/operations");
    expect(await screen.findByText(/workflow operations center/i)).toBeInTheDocument();
    expect(await screen.findByText("42", { exact: false })).toBeInTheDocument();
    expect(screen.getByText("Active Workflows")).toBeInTheDocument();
  });
});
