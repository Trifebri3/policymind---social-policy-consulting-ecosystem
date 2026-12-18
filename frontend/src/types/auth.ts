export type UserRole =
  | "platform_super_admin"
  | "organization_admin"
  | "project_manager"
  | "researcher_analyst"
  | "reviewer"
  | "viewer";

export interface OrganizationSummary {
  id: string;
  name: string;
  tenant_id: string;
}

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  roles: UserRole[];
  permissions: string[];
  organization: OrganizationSummary;
  auth_source: "backend" | "dev_adapter";
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface ChangePasswordPayload {
  current_password: string;
  new_password: string;
}
