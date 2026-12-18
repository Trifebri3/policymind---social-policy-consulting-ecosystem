import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Save } from "lucide-react";
import { ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs } from "@/components/ui/data-table";
import { Select, Switch } from "@/components/ui/select";
import { canPerformAction } from "@/lib/permissions";
import { useTranslation } from "@/lib/i18n";
import { governanceService } from "@/services/governance-service";
import { useAuthStore } from "@/stores/auth-store";
import { useUiStore } from "@/stores/ui-store";

export function OrganizationSettingsPage() {
  const user = useAuthStore((s) => s.user);
  const addToast = useUiStore((s) => s.addToast);
  const { bi } = useTranslation();
  const queryClient = useQueryClient();
  const orgId = user?.organization.id || "ORG-DEMO-01";
  const canUpdate = canPerformAction(user, "admin:write") || canPerformAction(user, "organization.update");

  const [tab, setTab] = useState("governance");

  const settingsQuery = useQuery({
    queryKey: ["admin", "org-settings", orgId],
    queryFn: ({ signal }) => governanceService.getGovernanceSettings(orgId, signal),
  });

  const updateMut = useMutation({
    mutationFn: (patch: Record<string, unknown>) => governanceService.updateGovernanceSettings(orgId, patch),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin", "org-settings"] });
      addToast({ title: "Organization governance settings saved", variant: "success" });
    },
  });

  if (settingsQuery.isLoading) return <LoadingState message="Loading organization settings..." />;
  if (settingsQuery.isError || !settingsQuery.data) {
    return <ErrorState description="Failed to load organization settings." />;
  }

  const s = settingsQuery.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Pengaturan Organisasi", "Organization Settings")}</h1>
        <p className="text-sm text-[var(--pm-text-muted)]">
          {bi("Tata kelola data instansi, kontrol AI eksternal, dan kebijakan ruang kerja", "Institutional data governance, external AI controls, and workspace policy")}
        </p>
      </div>

      {/* Organization governance settings */}

      <Tabs
        activeKey={tab}
        onChange={setTab}
        tabs={[
          { key: "governance", label: bi("Tata Kelola Data", "Data Governance") },
          { key: "workspace", label: bi("Preferensi Ruang Kerja", "Workspace Preferences") },
        ]}
      />

      {tab === "governance" ? (
        <Card>
          <CardHeader>
            <CardTitle>Data Governance & AI Processing Policy</CardTitle>
            <CardDescription>Controls knowledge approval, external AI sharing, and export policy</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <Select
              label="Default Data Classification"
              disabled={!canUpdate}
              value={s.data_classification}
              onChange={(e) => updateMut.mutate({ data_classification: e.target.value })}
              options={[
                { value: "restricted", label: "Restricted (Institutional Only)" },
                { value: "internal", label: "Internal" },
                { value: "public", label: "Public" },
              ]}
            />
            <Switch
              label="Require Human Approval before publishing to Trusted Knowledge"
              disabled={!canUpdate}
              checked={s.require_human_approval_for_knowledge}
              onChange={(checked) => updateMut.mutate({ require_human_approval_for_knowledge: checked })}
            />
            <Switch
              label="Allow External AI Processing (disable to keep all documents strictly local)"
              disabled={!canUpdate}
              checked={s.allow_external_ai_processing}
              onChange={(checked) => updateMut.mutate({ allow_external_ai_processing: checked })}
            />
            <Switch
              label="Allow Decision Report PDF/DOCX Export"
              disabled={!canUpdate}
              checked={s.allow_report_export}
              onChange={(checked) => updateMut.mutate({ allow_report_export: checked })}
            />
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>Retention & Review Policy</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <p>Document Retention: {s.document_retention_days} days</p>
            <p>Audit Log Retention: {s.audit_retention_days} days</p>
            <p>Minimum Reviewers Required: {s.min_reviewers_required}</p>
            {canUpdate && (
              <Button size="sm" variant="outline" onClick={() => updateMut.mutate({ min_reviewers_required: 2 })}>
                <Save className="h-4 w-4" />
                Require 2 Reviewers
              </Button>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
