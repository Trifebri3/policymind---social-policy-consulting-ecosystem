import type { UserProfile, UserRole } from "@/types/auth";

export function hasPermission(user: UserProfile | null, permission?: string): boolean {
  if (!user) return false;
  if (!permission) return true;
  if (user.permissions.includes("*")) return true;
  return user.permissions.includes(permission);
}

export function hasRole(user: UserProfile | null, role: UserRole): boolean {
  if (!user) return false;
  return user.roles.includes(role);
}

export function canAccessRoute(
  user: UserProfile | null,
  requiredPermissions?: string[],
  requiredRoles?: UserRole[]
): boolean {
  if (!user) return false;
  const permOk =
    !requiredPermissions ||
    requiredPermissions.length === 0 ||
    requiredPermissions.some((p) => hasPermission(user, p));
  const roleOk =
    !requiredRoles ||
    requiredRoles.length === 0 ||
    requiredRoles.some((r) => hasRole(user, r));
  return permOk && roleOk;
}

export function canPerformAction(user: UserProfile | null, permission: string): boolean {
  return hasPermission(user, permission);
}
