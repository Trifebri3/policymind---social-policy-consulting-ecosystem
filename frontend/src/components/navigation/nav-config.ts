import {
  BookOpen,
  Briefcase,
  Cpu,
  FileBarChart2,
  FolderKanban,
  LayoutDashboard,
  MessageSquare,
  Settings,
  Users,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

export interface NavItem {
  label: string;
  to: string;
  icon: LucideIcon;
  requiredPermissions?: string[];
  featured?: boolean;
}

export interface NavGroup {
  title: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    title: "WORKSPACE",
    items: [
      { label: "Beranda", to: "/app/overview", icon: LayoutDashboard, requiredPermissions: ["overview:read"] },
      { label: "Mulai Analisis", to: "/app/assistant", icon: MessageSquare, requiredPermissions: ["overview:read"], featured: true },
      { label: "Program Saya", to: "/app/projects", icon: FolderKanban, requiredPermissions: ["projects:read"] },
      { label: "Dokumen & Laporan", to: "/app/reports", icon: FileBarChart2, requiredPermissions: ["reports:read"] },
    ],
  },
  {
    title: "KNOWLEDGE",
    items: [
      { label: "Basis Pengetahuan", to: "/app/knowledge", icon: BookOpen, requiredPermissions: ["knowledge:read"] },
    ],
  },
  {
    title: "ADMINISTRATION",
    items: [
      { label: "Profil Organisasi", to: "/app/organization", icon: Briefcase, requiredPermissions: ["overview:read"] },
      { label: "Anggota & Akses", to: "/app/members", icon: Users, requiredPermissions: ["admin:read", "members.read"] },
      { label: "Mesin AI & Training", to: "/app/administration/ai-engine", icon: Cpu, requiredPermissions: ["admin:read"] },
      { label: "Pengaturan", to: "/app/settings", icon: Settings, requiredPermissions: ["admin:read", "organization.update"] },
    ],
  },
];
