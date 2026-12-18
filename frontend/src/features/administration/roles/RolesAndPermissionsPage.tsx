import { useQuery } from "@tanstack/react-query";
import { Check, Minus } from "lucide-react";
import { ErrorState, LoadingState } from "@/components/feedback/states";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { BASELINE_PERMISSIONS, governanceService } from "@/services/governance-service";
import { useTranslation } from "@/lib/i18n";
import { useAuthStore } from "@/stores/auth-store";

export function RolesAndPermissionsPage() {
  const user = useAuthStore((s) => s.user);
  const { bi } = useTranslation();
  const orgId = user?.organization.id || "ORG-DEMO-01";

  const rolesQuery = useQuery({
    queryKey: ["admin", "roles", orgId],
    queryFn: ({ signal }) => governanceService.listRoles(orgId, signal),
  });

  if (rolesQuery.isLoading) return <LoadingState message="Loading RBAC roles and permissions..." />;
  if (rolesQuery.isError || !rolesQuery.data) return <ErrorState description="Failed to load roles." />;

  const roles = rolesQuery.data.items;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Peran & Matriks Hak Akses", "Roles & Permission Matrix")}</h1>
        <p className="text-sm text-[var(--pm-text-muted)]">
          {bi("Hak akses RBAC terperinci yang ditegakkan oleh kebijakan otorisasi backend", "Granular RBAC permissions enforced by backend authorization policy")}
        </p>
      </div>

      {/* Institutional RBAC Roles */}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {roles.map((r) => (
          <Card key={r.role_id}>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>{r.name}</CardTitle>
                <Badge>{r.permissions.length} perms</Badge>
              </div>
              <CardDescription>{r.description}</CardDescription>
            </CardHeader>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Permission Matrix</CardTitle>
          <CardDescription>Granular resource permissions across institutional roles</CardDescription>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-[var(--pm-border)] bg-[var(--pm-surface-muted)]">
                <th className="p-2.5 font-semibold">Permission</th>
                {roles.map((r) => (
                  <th key={r.role_id} className="p-2.5 font-semibold text-center">
                    {r.name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--pm-border)]">
              {BASELINE_PERMISSIONS.map((perm) => (
                <tr key={perm}>
                  <td className="p-2.5 font-mono text-[var(--pm-text)]">{perm}</td>
                  {roles.map((r) => (
                    <td key={r.role_id} className="p-2.5 text-center">
                      {r.permissions.includes(perm) ? (
                        <Check className="h-4 w-4 text-[var(--pm-success)] inline" aria-label="Allowed" />
                      ) : (
                        <Minus className="h-4 w-4 text-[var(--pm-text-muted)] inline" aria-label="Denied" />
                      )}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}
