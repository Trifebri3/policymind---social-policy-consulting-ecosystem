export type MemberAccountStatus =
  | "invited"
  | "active"
  | "suspended"
  | "deactivated"
  | "invitation_expired";

export interface OrganizationMember {
  user_id: string;
  full_name: string;
  email: string;
  organization_id: string;
  role: string;
  project_ids: string[];
  status: MemberAccountStatus;
  last_active: string | null;
}

export type InvitationStatus = "invited" | "accepted" | "expired" | "revoked";

export interface InvitationItem {
  invitation_id: string;
  email: string;
  organization_id: string;
  role: string;
  project_ids: string[];
  status: InvitationStatus;
  expires_at: string | null;
  invited_by: string;
}

export interface RoleRecord {
  role_id: string;
  name: string;
  description: string;
  permissions: string[];
  is_system_role: boolean;
}

export interface ProjectMemberItem {
  user_id: string;
  full_name: string;
  email: string;
  organization_role: string;
  project_role: string;
}

export interface OrganizationGovernanceSettings {
  data_classification: "internal" | "restricted" | "public";
  document_retention_days: number;
  require_human_approval_for_knowledge: boolean;
  min_reviewers_required: number;
  allow_external_ai_processing: boolean;
  allow_report_export: boolean;
  audit_retention_days: number;
  is_demo_data?: boolean;
}

export type NotificationCategory =
  | "project"
  | "document"
  | "extraction"
  | "review"
  | "analysis"
  | "report"
  | "governance"
  | "invitation";

export interface NotificationItem {
  notification_id: string;
  category: NotificationCategory;
  title: string;
  message: string;
  read: boolean;
  target_route?: string;
  created_at: string;
}

export interface AuditEventItem {
  event_id: string;
  organization_id: string;
  actor_id: string;
  action: string;
  resource_type: string;
  resource_id: string;
  timestamp: string;
  result: "success" | "failure";
  metadata: Record<string, unknown>;
}

export interface UserPreferences {
  language: "en" | "id";
  timezone: string;
  date_format: "YYYY-MM-DD" | "DD/MM/YYYY";
  default_landing_page: string;
  email_notifications: boolean;
}
