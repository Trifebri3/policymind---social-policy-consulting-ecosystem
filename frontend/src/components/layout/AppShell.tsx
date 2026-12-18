import { useState } from "react";
import { Bell, ChevronLeft, ChevronRight, KeyRound, LogOut, Menu, User as UserIcon } from "lucide-react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { NAV_GROUPS } from "@/components/navigation/nav-config";
import { Badge } from "@/components/ui/card";
import { BrandLogo } from "@/components/ui/BrandLogo";
import { LanguageSwitcher } from "@/components/ui/LanguageSwitcher";
import { Breadcrumb } from "@/components/ui/data-table";
import { Drawer } from "@/components/ui/dialog";
import { ToastContainer } from "@/components/feedback/states";
import { ChangePasswordDialog } from "@/features/auth/AuthPages";
import { useTranslation } from "@/lib/i18n";
import { canAccessRoute } from "@/lib/permissions";
import { cn } from "@/lib/utils";
import { authAdapter } from "@/services/auth-adapter";
import { useAuthStore } from "@/stores/auth-store";
import { useUiStore } from "@/stores/ui-store";

function SidebarContent({ collapsed, onNavigate }: { collapsed: boolean; onNavigate?: () => void }) {
  const user = useAuthStore((s) => s.user);
  const { t } = useTranslation();
  return (
    <nav aria-label="Primary navigation" className="space-y-5">
      {NAV_GROUPS.map((group) => {
        const visibleItems = group.items.filter((item) =>
          canAccessRoute(user, item.requiredPermissions)
        );
        if (visibleItems.length === 0) return null;
        return (
          <div key={group.title}>
            {!collapsed && (
              <p className="px-3 mb-1.5 text-[11px] font-semibold tracking-wider text-[var(--pm-text-muted)]">
                {t(`nav.group.${group.title}`, group.title)}
              </p>
            )}
            <ul className="space-y-0.5">
              {visibleItems.map((item) => {
                const Icon = item.icon;
                const label = t(`nav.item.${item.label}`, item.label);
                return (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      onClick={onNavigate}
                      className={({ isActive }) =>
                        cn(
                          "flex items-center gap-2.5 rounded-[var(--pm-radius-md)] px-3 py-2 text-sm transition-all duration-200",
                          isActive
                            ? "bg-gradient-to-r from-[#0f766e] to-[#14968c] text-white font-medium shadow-[0_4px_12px_-3px_rgba(15,118,110,0.35)]"
                            : "text-[var(--pm-text)] hover:bg-[var(--pm-secondary)] hover:text-[#0f766e] hover:translate-x-0.5"
                        )
                      }
                      title={collapsed ? label : undefined}
                    >
                      <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                      {!collapsed && <span className="truncate">{label}</span>}
                    </NavLink>
                  </li>
                );
              })}
            </ul>
          </div>
        );
      })}
    </nav>
  );
}

export function AppShell() {
  const { user, clearSession } = useAuthStore();
  const { sidebarCollapsed, toggleSidebar, mobileNavOpen, setMobileNavOpen, addToast } = useUiStore();
  const { t } = useTranslation();
  const [profileOpen, setProfileOpen] = useState(false);
  const [changePwdOpen, setChangePwdOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  const segments = location.pathname.split("/").filter(Boolean);
  const breadcrumbItems = segments.map((seg, i) => ({
    label: seg.charAt(0).toUpperCase() + seg.slice(1).replace(/-/g, " "),
    to: i < segments.length - 1 ? `/${segments.slice(0, i + 1).join("/")}` : undefined,
  }));

  async function handleLogout() {
    await authAdapter.logout();
    clearSession();
    addToast({ title: "Signed out", variant: "info" });
    navigate("/login");
  }

  return (
    <div className="min-h-screen flex bg-[var(--pm-bg)] text-[var(--pm-text)]">
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          "hidden lg:flex flex-col border-r border-[var(--pm-border)] bg-white/95 backdrop-blur-sm transition-all duration-300 ease-out",
          sidebarCollapsed ? "w-16" : "w-64"
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-[var(--pm-border)] px-3.5">
          <BrandLogo variant="sidebar" collapsed={sidebarCollapsed} />
          <button
            type="button"
            onClick={toggleSidebar}
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="rounded p-1 text-[var(--pm-text-muted)] hover:bg-[var(--pm-secondary)]"
          >
            {sidebarCollapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-3">
          <SidebarContent collapsed={sidebarCollapsed} />
        </div>
      </aside>

      {/* Mobile Navigation Drawer */}
      <Drawer open={mobileNavOpen} onClose={() => setMobileNavOpen(false)} title="POLICYMIND">
        <SidebarContent collapsed={false} onNavigate={() => setMobileNavOpen(false)} />
      </Drawer>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 bg-gradient-to-br from-white via-[#fafefe] to-[#f3fbfa]">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-[var(--pm-border)] bg-white/85 backdrop-blur-md px-4 lg:px-6 transition-colors">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileNavOpen(true)}
              aria-label="Open navigation menu"
              className="lg:hidden rounded p-1.5 text-[var(--pm-text)] hover:bg-[var(--pm-secondary)]"
            >
              <Menu className="h-5 w-5" />
            </button>
            <Breadcrumb items={breadcrumbItems} />
          </div>

          <div className="flex items-center gap-3">
            <LanguageSwitcher />
            {user && (
              <Badge variant="default" className="hidden sm:inline-flex">
                {user.organization.name}
              </Badge>
            )}
            <button
              type="button"
              aria-label="Notifications (coming soon)"
              onClick={() =>
                addToast({
                  title: "Notification Center",
                  description: "Full notifications arrive in Sprint 9D.",
                  variant: "info",
                })
              }
              className="rounded-full p-2 text-[var(--pm-text-muted)] hover:bg-[var(--pm-secondary)]"
            >
              <Bell className="h-4 w-4" />
            </button>

            <div className="relative">
              <button
                type="button"
                onClick={() => setProfileOpen((v) => !v)}
                aria-expanded={profileOpen}
                aria-label="User profile menu"
                className="flex items-center gap-2 rounded-[var(--pm-radius-md)] border border-[var(--pm-border)] px-2.5 py-1.5 text-sm hover:bg-[var(--pm-surface-muted)]"
              >
                <UserIcon className="h-4 w-4 text-[var(--pm-primary)]" />
                <span className="hidden md:inline max-w-[140px] truncate">{user?.full_name || "User"}</span>
              </button>

              {profileOpen && (
                <div
                  role="menu"
                  className="absolute right-0 mt-2 w-56 rounded-[var(--pm-radius-md)] border border-[var(--pm-border)] bg-[var(--pm-surface)] p-1.5 shadow-[var(--pm-shadow-md)]"
                >
                  <div className="px-3 py-2 border-b border-[var(--pm-border)]">
                    <p className="text-xs font-semibold text-[var(--pm-text)] truncate">{user?.email}</p>
                    <p className="text-[11px] text-[var(--pm-text-muted)]">
                      {user?.roles.join(", ")}
                    </p>
                  </div>
                  <button
                    type="button"
                    role="menuitem"
                    onClick={() => {
                      setProfileOpen(false);
                      setChangePwdOpen(true);
                    }}
                    className="flex w-full items-center gap-2 rounded px-3 py-2 text-sm text-[var(--pm-text)] hover:bg-[var(--pm-secondary)]"
                  >
                    <KeyRound className="h-4 w-4" />
                    {t("changePassword")}
                  </button>
                  <button
                    type="button"
                    role="menuitem"
                    onClick={handleLogout}
                    className="flex w-full items-center gap-2 rounded px-3 py-2 text-sm text-[var(--pm-danger)] hover:bg-[var(--pm-danger-bg)]"
                  >
                    <LogOut className="h-4 w-4" />
                    {t("signOut")}
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main key={location.pathname} className="pm-animate-fade-up flex-1 p-4 lg:p-6 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>

      <ChangePasswordDialog open={changePwdOpen} onClose={() => setChangePwdOpen(false)} />
      <ToastContainer />
    </div>
  );
}
