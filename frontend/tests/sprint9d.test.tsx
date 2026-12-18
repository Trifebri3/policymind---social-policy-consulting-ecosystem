import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it } from "vitest";
import { AppRoutes } from "@/app/router";
import { governanceService } from "@/services/governance-service";
import { useAuthStore } from "@/stores/auth-store";
import type { UserProfile } from "@/types/auth";

const orgAdmin: UserProfile = {
  id: "USR-01",
  email: "admin@bappeda.go.id",
  full_name: "Dr. Rina Kusuma",
  roles: ["organization_admin"],
  permissions: ["*"],
  organization: { id: "ORG-DEMO-01", name: "Bappeda Jabar", tenant_id: "default_tenant" },
  auth_source: "dev_adapter",
};

const viewerUser: UserProfile = {
  id: "USR-99",
  email: "viewer@bappeda.go.id",
  full_name: "Viewer",
  roles: ["viewer"],
  permissions: ["overview:read"],
  organization: { id: "ORG-DEMO-01", name: "Bappeda Jabar", tenant_id: "default_tenant" },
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
  useAuthStore.setState({ user: orgAdmin, isRestoring: false, sessionExpired: false });
});

describe("Sprint 9D — Administration, RBAC, Governance & Audit Trail", () => {
  it("lists members, sends invitation, and revokes invitation", async () => {
    renderApp("/app/members");
    expect(await screen.findByText(/dr\. rina kusuma/i)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /invite member/i }));
    await userEvent.type(screen.getByLabelText(/email address/i), "new@bappeda.go.id");
    await userEvent.click(screen.getByRole("button", { name: /send invitation/i }));

    await userEvent.click(await screen.findByRole("tab", { name: /invitations/i }));
    expect(await screen.findByText("new@bappeda.go.id")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /revoke/i }));
    await waitFor(() => expect(screen.getByText("revoked")).toBeInTheDocument());
  });

  it("prevents privilege escalation to platform_super_admin", async () => {
    await expect(
      governanceService.updateMemberRole("USR-02", "platform_super_admin", "organization_admin")
    ).rejects.toMatchObject({ status: 403, code: "PRIVILEGE_ESCALATION_DENIED" });
  });

  it("renders RBAC Permission Matrix and Project Membership separation", async () => {
    renderApp("/app/roles");
    expect(await screen.findByRole("heading", { name: /roles & permission matrix/i })).toBeInTheDocument();
    expect(screen.getByText("knowledge.review")).toBeInTheDocument();

    renderApp("/app/administration/projects/PRJ-DEMO-01/members");
    expect(await screen.findByText(/project_owner/i)).toBeInTheDocument();
  });

  it("renders Organization Settings, Notifications, Audit Trail, and Account Profile", async () => {
    renderApp("/app/settings");
    expect(await screen.findByText(/data governance & ai processing policy/i)).toBeInTheDocument();

    renderApp("/app/administration/notifications");
    expect(await screen.findByText(/candidates pending review/i)).toBeInTheDocument();

    renderApp("/app/administration/audit-logs");
    expect(await screen.findByText("member.role_assigned")).toBeInTheDocument();

    renderApp("/app/settings/profile");
    expect(await screen.findByText(/account & personal preferences/i)).toBeInTheDocument();
  });

  it("blocks unauthorized direct URL access to Audit Trail", () => {
    useAuthStore.setState({ user: viewerUser, isRestoring: false, sessionExpired: false });
    renderApp("/app/administration/audit-logs");
    expect(screen.getByText(/access restricted/i)).toBeInTheDocument();
  });
});
