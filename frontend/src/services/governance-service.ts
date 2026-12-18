import { apiClient, type NormalizedApiError } from "@/lib/api-client";
import type {
  AuditEventItem,
  InvitationItem,
  NotificationItem,
  OrganizationGovernanceSettings,
  OrganizationMember,
  ProjectMemberItem,
  RoleRecord,
  UserPreferences,
} from "@/types/governance";

export const BASELINE_PERMISSIONS: string[] = [
  "organization.read",
  "organization.update",
  "members.read",
  "members.invite",
  "members.manage",
  "projects.create",
  "projects.update",
  "documents.upload",
  "documents.delete",
  "knowledge.review",
  "analysis.run",
  "analysis.review",
  "reports.export",
  "audit.read",
];

const DEMO_MEMBERS: OrganizationMember[] = [
  {
    user_id: "USR-01",
    full_name: "Dr. Rina Kusuma",
    email: "admin@policymind.id",
    organization_id: "ORG-DEMO-01",
    role: "organization_admin",
    project_ids: ["PRJ-DEMO-01"],
    status: "active",
    last_active: "2026-12-18T10:15:00Z",
  },
  {
    user_id: "USR-02",
    full_name: "Budi Santoso",
    email: "analyst@policymind.id",
    organization_id: "ORG-DEMO-01",
    role: "researcher_analyst",
    project_ids: ["PRJ-DEMO-01", "PRJ-DEMO-02"],
    status: "active",
    last_active: "2026-12-18T09:40:00Z",
  },
  {
    user_id: "USR-03",
    full_name: "Siti Aminah",
    email: "reviewer@policymind.id",
    organization_id: "ORG-DEMO-01",
    role: "reviewer",
    project_ids: ["PRJ-DEMO-01"],
    status: "active",
    last_active: "2026-12-17T16:20:00Z",
  },
];

const DEMO_ROLES: RoleRecord[] = [
  {
    role_id: "platform_super_admin",
    name: "Platform Super Admin",
    description: "Cross-platform governance & tenant administration",
    permissions: BASELINE_PERMISSIONS,
    is_system_role: true,
  },
  {
    role_id: "organization_admin",
    name: "Organization Admin",
    description: "Manages institutional workspace, members, and settings",
    permissions: BASELINE_PERMISSIONS.filter((p) => p !== "platform.manage"),
    is_system_role: true,
  },
  {
    role_id: "project_manager",
    name: "Project Manager",
    description: "Manages projects, project memberships, and analyses",
    permissions: ["organization.read", "members.read", "projects.create", "projects.update", "analysis.run", "reports.export"],
    is_system_role: true,
  },
  {
    role_id: "researcher_analyst",
    name: "Researcher / Analyst",
    description: "Uploads documents, runs analyses, and explores knowledge",
    permissions: ["organization.read", "documents.upload", "analysis.run", "reports.export"],
    is_system_role: true,
  },
  {
    role_id: "reviewer",
    name: "Reviewer",
    description: "Reviews extracted knowledge, analyses, and decision reports",
    permissions: ["organization.read", "knowledge.review", "analysis.review"],
    is_system_role: true,
  },
  {
    role_id: "viewer",
    name: "Viewer",
    description: "Read-only access to approved institutional outputs",
    permissions: ["organization.read"],
    is_system_role: true,
  },
];

const DEMO_NOTIFICATIONS: NotificationItem[] = [
  {
    notification_id: "NTF-01",
    category: "review",
    title: "Candidates Pending Review",
    message: "New extracted claims are awaiting human verification in Knowledge Review.",
    read: false,
    target_route: "/app/knowledge/review",
    created_at: "2026-12-18T10:00:00Z",
  },
  {
    notification_id: "NTF-02",
    category: "analysis",
    title: "Workflow Completed",
    message: "Decision analysis workflow completed technical execution (review required).",
    read: true,
    target_route: "/app/intelligence/history",
    created_at: "2026-12-18T08:30:00Z",
  },
];

const DEMO_AUDIT_EVENTS: AuditEventItem[] = [
  {
    event_id: "EVT-001",
    organization_id: "ORG-DEMO-01",
    actor_id: "admin@policymind.id",
    action: "member.role_assigned",
    resource_type: "organization_member",
    resource_id: "USR-02",
    timestamp: "2026-12-18T10:12:00Z",
    result: "success",
    metadata: { assigned_role: "researcher_analyst" },
  },
  {
    event_id: "EVT-002",
    organization_id: "ORG-DEMO-01",
    actor_id: "reviewer@policymind.id",
    action: "knowledge.approved",
    resource_type: "knowledge_record",
    resource_id: "KWD-001",
    timestamp: "2026-12-18T09:50:00Z",
    result: "success",
    metadata: { review_status: "approved" },
  },
  {
    event_id: "EVT-003",
    organization_id: "ORG-DEMO-01",
    actor_id: "viewer@policymind.id",
    action: "settings.update_attempted",
    resource_type: "organization_settings",
    resource_id: "ORG-DEMO-01",
    timestamp: "2026-12-18T09:15:00Z",
    result: "failure",
    metadata: { reason: "FORBIDDEN" },
  },
];

function isFallbackError(err: unknown): boolean {
  const s = (err as NormalizedApiError).status;
  return s === 404 || s === 0;
}

export const governanceService = {
  async listMembers(orgId: string, signal?: AbortSignal): Promise<{ items: OrganizationMember[]; is_demo_data: boolean }> {
    try {
      const resp = await apiClient.get<{ items: OrganizationMember[] }>(`/organizations/${orgId}/members`, { signal });
      return { items: resp.data.items, is_demo_data: false };
    } catch (err) {
      if (isFallbackError(err)) {
        const raw = sessionStorage.getItem("pm_demo_members");
        const items = raw ? (JSON.parse(raw) as OrganizationMember[]) : DEMO_MEMBERS;
        return { items, is_demo_data: true };
      }
      throw err;
    }
  },

  async updateMemberRole(
    memberId: string,
    role: string,
    currentActorRole: string
  ): Promise<OrganizationMember> {
    try {
      const resp = await apiClient.put<OrganizationMember>(`/members/${memberId}/role`, { role });
      return resp.data;
    } catch (err) {
      if (isFallbackError(err)) {
        // Prevent privilege escalation in adapter too (non-super-admin cannot assign platform_super_admin)
        if (role === "platform_super_admin" && currentActorRole !== "platform_super_admin") {
          throw {
            status: 403,
            code: "PRIVILEGE_ESCALATION_DENIED",
            message: "Only Platform Super Admin can assign platform_super_admin.",
          } satisfies NormalizedApiError;
        }
        const { items } = await this.listMembers("ORG-DEMO-01");
        const updated = items.map((m) => (m.user_id === memberId ? { ...m, role } : m));
        sessionStorage.setItem("pm_demo_members", JSON.stringify(updated));
        const target = updated.find((m) => m.user_id === memberId);
        if (!target) throw { status: 404, code: "MEMBER_NOT_FOUND", message: "Member not found." };
        return target;
      }
      throw err;
    }
  },

  async listInvitations(orgId: string, signal?: AbortSignal): Promise<{ items: InvitationItem[]; is_demo_data: boolean }> {
    try {
      const resp = await apiClient.get<{ items: InvitationItem[] }>(`/organizations/${orgId}/invitations`, { signal });
      return { items: resp.data.items, is_demo_data: false };
    } catch (err) {
      if (isFallbackError(err)) {
        const raw = sessionStorage.getItem("pm_demo_invitations");
        return { items: raw ? (JSON.parse(raw) as InvitationItem[]) : [], is_demo_data: true };
      }
      throw err;
    }
  },

  async createInvitation(
    orgId: string,
    payload: { email: string; role: string; project_ids: string[]; invited_by: string }
  ): Promise<InvitationItem> {
    try {
      const resp = await apiClient.post<InvitationItem>(`/organizations/${orgId}/invitations`, payload);
      return resp.data;
    } catch (err) {
      if (isFallbackError(err)) {
        const { items } = await this.listInvitations(orgId);
        const created: InvitationItem = {
          invitation_id: `INV-${Date.now().toString(36).toUpperCase()}`,
          email: payload.email,
          organization_id: orgId,
          role: payload.role,
          project_ids: payload.project_ids,
          status: "invited",
          expires_at: new Date(Date.now() + 7 * 86400_000).toISOString(),
          invited_by: payload.invited_by,
        };
        sessionStorage.setItem("pm_demo_invitations", JSON.stringify([created, ...items]));
        return created;
      }
      throw err;
    }
  },

  async revokeInvitation(invitationId: string): Promise<void> {
    try {
      await apiClient.delete(`/invitations/${invitationId}`);
    } catch (err) {
      if (isFallbackError(err)) {
        const { items } = await this.listInvitations("ORG-DEMO-01");
        const updated = items.map((i) =>
          i.invitation_id === invitationId ? { ...i, status: "revoked" as const } : i
        );
        sessionStorage.setItem("pm_demo_invitations", JSON.stringify(updated));
        return;
      }
      throw err;
    }
  },

  async listRoles(orgId: string, signal?: AbortSignal): Promise<{ items: RoleRecord[]; is_demo_data: boolean }> {
    try {
      const resp = await apiClient.get<{ items: RoleRecord[] }>(`/organizations/${orgId}/roles`, { signal });
      return { items: resp.data.items, is_demo_data: false };
    } catch (err) {
      if (isFallbackError(err)) {
        return { items: DEMO_ROLES, is_demo_data: true };
      }
      throw err;
    }
  },

  async listProjectMembers(projectId: string, signal?: AbortSignal): Promise<{ items: ProjectMemberItem[]; is_demo_data: boolean }> {
    try {
      const resp = await apiClient.get<{ items: ProjectMemberItem[] }>(`/projects/${projectId}/members`, { signal });
      return { items: resp.data.items, is_demo_data: false };
    } catch (err) {
      if (isFallbackError(err)) {
        const raw = sessionStorage.getItem(`pm_demo_prj_members_${projectId}`);
        const items: ProjectMemberItem[] = raw
          ? JSON.parse(raw)
          : [
              {
                user_id: "USR-01",
                full_name: "Dr. Rina Kusuma",
                email: "admin@policymind.id",
                organization_role: "organization_admin",
                project_role: "project_owner",
              },
              {
                user_id: "USR-02",
                full_name: "Budi Santoso",
                email: "analyst@policymind.id",
                organization_role: "researcher_analyst",
                project_role: "analyst",
              },
            ];
        return { items, is_demo_data: true };
      }
      throw err;
    }
  },

  async getGovernanceSettings(orgId: string, signal?: AbortSignal): Promise<OrganizationGovernanceSettings> {
    try {
      const resp = await apiClient.get<OrganizationGovernanceSettings>(`/organizations/${orgId}/settings`, { signal });
      return { ...resp.data, is_demo_data: false };
    } catch (err) {
      if (isFallbackError(err)) {
        const raw = sessionStorage.getItem("pm_demo_gov_settings");
        return raw
          ? (JSON.parse(raw) as OrganizationGovernanceSettings)
          : {
              data_classification: "restricted",
              document_retention_days: 365,
              require_human_approval_for_knowledge: true,
              min_reviewers_required: 1,
              allow_external_ai_processing: false,
              allow_report_export: true,
              audit_retention_days: 730,
              is_demo_data: true,
            };
      }
      throw err;
    }
  },

  async updateGovernanceSettings(
    orgId: string,
    patch: Partial<OrganizationGovernanceSettings>
  ): Promise<OrganizationGovernanceSettings> {
    try {
      const resp = await apiClient.patch<OrganizationGovernanceSettings>(`/organizations/${orgId}/settings`, patch);
      return { ...resp.data, is_demo_data: false };
    } catch (err) {
      if (isFallbackError(err)) {
        const current = await this.getGovernanceSettings(orgId);
        const updated = { ...current, ...patch, is_demo_data: true };
        sessionStorage.setItem("pm_demo_gov_settings", JSON.stringify(updated));
        return updated;
      }
      throw err;
    }
  },

  async listNotifications(signal?: AbortSignal): Promise<{ items: NotificationItem[]; is_demo_data: boolean }> {
    try {
      const resp = await apiClient.get<{ items: NotificationItem[] }>("/notifications", { signal });
      return { items: resp.data.items, is_demo_data: false };
    } catch (err) {
      if (isFallbackError(err)) {
        const raw = sessionStorage.getItem("pm_demo_notifications");
        return { items: raw ? (JSON.parse(raw) as NotificationItem[]) : DEMO_NOTIFICATIONS, is_demo_data: true };
      }
      throw err;
    }
  },

  async markNotificationRead(notificationId: string): Promise<void> {
    try {
      await apiClient.patch(`/notifications/${notificationId}/read`);
    } catch (err) {
      if (isFallbackError(err)) {
        const { items } = await this.listNotifications();
        const updated = items.map((n) => (n.notification_id === notificationId ? { ...n, read: true } : n));
        sessionStorage.setItem("pm_demo_notifications", JSON.stringify(updated));
        return;
      }
      throw err;
    }
  },

  async listAuditLogs(orgId: string, signal?: AbortSignal): Promise<{ items: AuditEventItem[]; is_demo_data: boolean }> {
    try {
      const resp = await apiClient.get<{ items: AuditEventItem[] }>(`/organizations/${orgId}/audit-logs`, { signal });
      return { items: resp.data.items, is_demo_data: false };
    } catch (err) {
      if (isFallbackError(err)) {
        return { items: DEMO_AUDIT_EVENTS, is_demo_data: true };
      }
      throw err;
    }
  },

  async getUserPreferences(): Promise<UserPreferences> {
    const raw = sessionStorage.getItem("pm_user_preferences");
    return raw
      ? (JSON.parse(raw) as UserPreferences)
      : {
          language: "id",
          timezone: "Asia/Jakarta",
          date_format: "YYYY-MM-DD",
          default_landing_page: "/app/overview",
          email_notifications: true,
        };
  },

  async saveUserPreferences(prefs: UserPreferences): Promise<UserPreferences> {
    sessionStorage.setItem("pm_user_preferences", JSON.stringify(prefs));
    return prefs;
  },
};
