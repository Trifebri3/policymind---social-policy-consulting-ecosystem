import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Building2, Globe, Save } from "lucide-react";
import { ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { useTranslation } from "@/lib/i18n";
import { canPerformAction } from "@/lib/permissions";
import { organizationService } from "@/services/organization-service";
import { useAuthStore } from "@/stores/auth-store";
import { useUiStore } from "@/stores/ui-store";

const ORG_TYPES = [
  { value: "Government", label: "Government" },
  { value: "NGO", label: "NGO" },
  { value: "Research institution", label: "Research Institution" },
  { value: "University", label: "University" },
  { value: "Development agency", label: "Development Agency" },
  { value: "Philanthropic institution", label: "Philanthropic Institution" },
  { value: "International organization", label: "International Organization" },
];

export function OrganizationPage() {
  const user = useAuthStore((s) => s.user);
  const addToast = useUiStore((s) => s.addToast);
  const { bi } = useTranslation();
  const queryClient = useQueryClient();
  const canEdit = canPerformAction(user, "admin:write");

  const orgQuery = useQuery({
    queryKey: ["organization", "current"],
    queryFn: ({ signal }) => organizationService.getCurrent(signal),
  });

  const [editing, setEditing] = useState(false);
  const [name, setName] = useState("");
  const [orgType, setOrgType] = useState("Government");
  const [scope, setScope] = useState("");
  const [description, setDescription] = useState("");

  const updateMutation = useMutation({
    mutationFn: () =>
      organizationService.updateCurrent({
        name,
        organization_type: orgType,
        geographic_scope: scope,
        description,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["organization", "current"] });
      setEditing(false);
      addToast({ title: "Organization updated", variant: "success" });
    },
  });

  if (orgQuery.isLoading) return <LoadingState message="Loading organization workspace..." />;
  if (orgQuery.isError || !orgQuery.data) {
    return (
      <ErrorState
        description="Unable to load organization workspace."
        onRetry={() => orgQuery.refetch()}
      />
    );
  }

  const org = orgQuery.data;

  function startEdit() {
    setName(org.name);
    setOrgType(org.organization_type);
    setScope(org.geographic_scope);
    setDescription(org.description);
    setEditing(true);
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="h-11 w-11 rounded-[var(--pm-radius-md)] bg-[var(--pm-secondary)] flex items-center justify-center">
            <Building2 className="h-6 w-6 text-[var(--pm-primary)]" />
          </div>
          <div>
            <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{org.name}</h1>
            <p className="text-sm text-[var(--pm-text-muted)]">
              {org.code} • {org.organization_type} • {org.country}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={org.status === "active" ? "success" : "default"}>{org.status}</Badge>
          {canEdit && !editing && (
            <Button variant="outline" size="sm" onClick={startEdit}>
              {bi("Ubah Organisasi", "Edit Organization")}
            </Button>
          )}
        </div>
      </div>

      {/* Organization Profile */}

      {editing ? (
        <Card>
          <CardHeader>
            <CardTitle>{bi("Ubah Profil Organisasi", "Edit Organization Profile")}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <Input label="Organization Name" value={name} onChange={(e) => setName(e.target.value)} />
            <Select
              label="Organization Type"
              options={ORG_TYPES}
              value={orgType}
              onChange={(e) => setOrgType(e.target.value)}
            />
            <Input label="Geographic Scope" value={scope} onChange={(e) => setScope(e.target.value)} />
            <Textarea label="Description" value={description} onChange={(e) => setDescription(e.target.value)} />
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setEditing(false)}>
                Cancel
              </Button>
              <Button loading={updateMutation.isPending} onClick={() => updateMutation.mutate()}>
                <Save className="h-4 w-4" />
                Save Changes
              </Button>
            </div>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Institutional Mandate & Scope</CardTitle>
              <CardDescription>Primary boundary for tenant-isolated projects and knowledge</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm text-[var(--pm-text)]">{org.description}</p>
              <div className="flex items-center gap-2 text-sm text-[var(--pm-text-muted)]">
                <Globe className="h-4 w-4" />
                <span>Geographic Scope: {org.geographic_scope}</span>
              </div>
              <div>
                <p className="text-xs font-semibold uppercase text-[var(--pm-text-muted)] mb-2">
                  Primary Development Domains
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {org.primary_domains.map((d) => (
                    <Badge key={d}>{d}</Badge>
                  ))}
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Policy & SDG Priorities</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <p className="text-xs font-semibold uppercase text-[var(--pm-text-muted)] mb-2">SDG Priorities</p>
                <div className="flex flex-wrap gap-1.5">
                  {org.sdg_priorities.map((s) => (
                    <Badge key={s} variant="accent">{s}</Badge>
                  ))}
                </div>
              </div>
              <div>
                <p className="text-xs font-semibold uppercase text-[var(--pm-text-muted)] mb-2">Policy Priorities</p>
                <ul className="list-disc pl-4 text-sm space-y-1 text-[var(--pm-text)]">
                  {org.policy_priorities.map((p) => (
                    <li key={p}>{p}</li>
                  ))}
                </ul>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
