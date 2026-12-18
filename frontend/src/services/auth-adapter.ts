import { apiClient, type NormalizedApiError } from "@/lib/api-client";
import type { ChangePasswordPayload, LoginPayload, UserProfile, UserRole } from "@/types/auth";

const SESSION_KEY = "policymind_dev_session";

const ROLE_PERMISSIONS: Record<UserRole, string[]> = {
  platform_super_admin: ["*"],
  organization_admin: [
    "overview:read",
    "projects:read",
    "projects:write",
    "knowledge:read",
    "knowledge:write",
    "intelligence:read",
    "intelligence:write",
    "policy:read",
    "programs:read",
    "reports:read",
    "admin:read",
    "admin:write",
  ],
  project_manager: [
    "overview:read",
    "projects:read",
    "projects:write",
    "knowledge:read",
    "intelligence:read",
    "intelligence:write",
    "policy:read",
    "programs:read",
    "reports:read",
  ],
  researcher_analyst: [
    "overview:read",
    "projects:read",
    "knowledge:read",
    "knowledge:write",
    "intelligence:read",
    "intelligence:write",
    "policy:read",
    "programs:read",
    "reports:read",
  ],
  reviewer: [
    "overview:read",
    "projects:read",
    "knowledge:read",
    "knowledge:review",
    "reports:read",
    "reports:review",
  ],
  viewer: ["overview:read", "projects:read", "reports:read"],
};

function buildAdapterUser(email: string, role: UserRole = "researcher_analyst"): UserProfile {
  return {
    id: "USR-ADAPTER-01",
    email,
    full_name: email.split("@")[0] || "Institutional Analyst",
    roles: [role],
    permissions: ROLE_PERMISSIONS[role],
    organization: {
      id: "ORG-DEFAULT",
      name: "PolicyMind NGO Workspace",
      tenant_id: "default_tenant",
    },
    auth_source: "dev_adapter",
  };
}

export const authAdapter = {
  async login(payload: LoginPayload): Promise<UserProfile> {
    try {
      const resp = await apiClient.post<UserProfile>("/auth/login", payload);
      return { ...resp.data, auth_source: "backend" };
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      const allowAdapter = (import.meta.env.VITE_AUTH_MODE || "adapter") === "adapter";
      // Fallback only when backend /auth/login is not implemented yet (404) or network unavailable in dev adapter mode
      if (allowAdapter && (apiErr.status === 404 || apiErr.status === 0)) {
        if (!payload.email.includes("@") || payload.password.length < 6) {
          throw {
            status: 401,
            code: "INVALID_CREDENTIALS",
            message: "Invalid email or password (minimum 6 characters).",
          } satisfies NormalizedApiError;
        }
        const role: UserRole = payload.email.startsWith("admin")
          ? "organization_admin"
          : payload.email.startsWith("viewer")
          ? "viewer"
          : "researcher_analyst";
        const user = buildAdapterUser(payload.email, role);
        sessionStorage.setItem(SESSION_KEY, JSON.stringify(user));
        return user;
      }
      throw err;
    }
  },

  async restoreSession(): Promise<UserProfile | null> {
    try {
      const resp = await apiClient.get<UserProfile>("/auth/me");
      return { ...resp.data, auth_source: "backend" };
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      const allowAdapter = (import.meta.env.VITE_AUTH_MODE || "adapter") === "adapter";
      if (allowAdapter && (apiErr.status === 404 || apiErr.status === 0)) {
        const raw = sessionStorage.getItem(SESSION_KEY);
        return raw ? (JSON.parse(raw) as UserProfile) : null;
      }
      return null;
    }
  },

  async logout(): Promise<void> {
    try {
      await apiClient.post("/auth/logout");
    } catch {
      // Backend auth endpoint may not be mounted yet
    } finally {
      sessionStorage.removeItem(SESSION_KEY);
    }
  },

  async requestPasswordReset(email: string): Promise<{ mode: "backend" | "adapter" }> {
    try {
      await apiClient.post("/auth/forgot-password", { email });
      return { mode: "backend" };
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      if (apiErr.status === 404 || apiErr.status === 0) {
        return { mode: "adapter" };
      }
      throw err;
    }
  },

  async resetPassword(token: string, newPassword: string): Promise<{ mode: "backend" | "adapter" }> {
    try {
      await apiClient.post("/auth/reset-password", { token, new_password: newPassword });
      return { mode: "backend" };
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      if (apiErr.status === 404 || apiErr.status === 0) {
        return { mode: "adapter" };
      }
      throw err;
    }
  },

  async changePassword(payload: ChangePasswordPayload): Promise<{ mode: "backend" | "adapter" }> {
    try {
      await apiClient.post("/auth/change-password", payload);
      return { mode: "backend" };
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      if (apiErr.status === 404 || apiErr.status === 0) {
        return { mode: "adapter" };
      }
      throw err;
    }
  },
};
