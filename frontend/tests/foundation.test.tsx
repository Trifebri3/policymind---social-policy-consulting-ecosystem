import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AppRoutes } from "@/app/router";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { Input } from "@/components/ui/input";
import { canAccessRoute, canPerformAction, hasPermission, hasRole } from "@/lib/permissions";
import { useAuthStore } from "@/stores/auth-store";
import type { UserProfile } from "@/types/auth";

function renderWithRouter(initialEntries: string[]) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <MemoryRouter initialEntries={initialEntries}>
      <QueryClientProvider client={qc}>
        <AppRoutes />
      </QueryClientProvider>
    </MemoryRouter>
  );
}

const viewerUser: UserProfile = {
  id: "U-VIEW",
  email: "viewer@bappeda.go.id",
  full_name: "Viewer User",
  roles: ["viewer"],
  permissions: ["overview:read", "projects:read", "reports:read"],
  organization: { id: "ORG-1", name: "Bappeda Jabar", tenant_id: "tenant-jabar" },
  auth_source: "dev_adapter",
};

const adminUser: UserProfile = {
  id: "U-ADM",
  email: "admin@bappeda.go.id",
  full_name: "Admin User",
  roles: ["organization_admin"],
  permissions: ["overview:read", "projects:read", "admin:read", "admin:write"],
  organization: { id: "ORG-1", name: "Bappeda Jabar", tenant_id: "tenant-jabar" },
  auth_source: "dev_adapter",
};

describe("Design System & Feedback States", () => {
  it("renders Button loading and disabled states", () => {
    render(<Button loading>Saving</Button>);
    const btn = screen.getByRole("button", { name: /saving/i });
    expect(btn).toBeDisabled();
  });

  it("renders accessible Input with label and error", () => {
    render(<Input label="Email" error="Invalid email" />);
    const input = screen.getByLabelText("Email");
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByRole("alert")).toHaveTextContent("Invalid email");
  });

  it("renders DataTable empty state and populated rows", () => {
    const { rerender } = render(
      <DataTable<{ id: string }> columns={[{ key: "id", header: "ID", render: (r) => r.id }]} rows={[]} />
    );
    expect(screen.getByText(/no records available/i)).toBeInTheDocument();

    rerender(
      <DataTable<{ id: string }> columns={[{ key: "id", header: "ID", render: (r) => r.id }]} rows={[{ id: "DOC-1" }]} />
    );
    expect(screen.getByText("DOC-1")).toBeInTheDocument();
  });

  it("renders LoadingState, EmptyState, and ErrorState with retry", async () => {
    const onRetry = vi.fn();
    render(
      <>
        <LoadingState message="Loading..." />
        <EmptyState title="Empty" description="Nothing here" />
        <ErrorState description="Network down" onRetry={onRetry} />
      </>
    );
    expect(screen.getByText("Loading...")).toBeInTheDocument();
    expect(screen.getByText("Empty")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /retry/i }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});

describe("RBAC Permission Utilities", () => {
  it("evaluates permissions, roles, routes, and actions accurately", () => {
    expect(hasPermission(viewerUser, "overview:read")).toBe(true);
    expect(hasPermission(viewerUser, "admin:write")).toBe(false);
    expect(hasRole(adminUser, "organization_admin")).toBe(true);
    expect(canAccessRoute(viewerUser, ["admin:read"])).toBe(false);
    expect(canPerformAction(adminUser, "admin:write")).toBe(true);
  });
});

describe("Authentication, Protected Routes & Permission-Aware Navigation", () => {
  it("redirects unauthenticated user to /login", () => {
    useAuthStore.setState({ user: null, isRestoring: false, sessionExpired: false });
    renderWithRouter(["/app/overview"]);
    expect(screen.getByText(/sign in to workspace/i)).toBeInTheDocument();
  });

  it("validates login form and signs in via adapter", async () => {
    useAuthStore.setState({ user: null, isRestoring: false, sessionExpired: false });
    renderWithRouter(["/login"]);

    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByText(/enter a valid institutional email/i)).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText(/institutional email/i), "analyst@bappeda.go.id");
    await userEvent.type(screen.getByLabelText(/password/i), "secret123");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /welcome,/i })).toBeInTheDocument();
    });
  });

  it("blocks unauthorized routes and hides restricted sidebar items", async () => {
    useAuthStore.setState({ user: viewerUser, isRestoring: false, sessionExpired: false });
    renderWithRouter(["/app/settings"]);
    expect(screen.getByText(/access restricted/i)).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Members" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "New Analysis" })).not.toBeInTheDocument();
  });

  it("opens responsive mobile navigation drawer", async () => {
    useAuthStore.setState({ user: adminUser, isRestoring: false, sessionExpired: false });
    renderWithRouter(["/app/overview"]);
    await userEvent.click(screen.getByRole("button", { name: /open navigation menu/i }));
    expect(screen.getByRole("dialog", { name: "POLICYMIND" })).toBeInTheDocument();
  });
});
