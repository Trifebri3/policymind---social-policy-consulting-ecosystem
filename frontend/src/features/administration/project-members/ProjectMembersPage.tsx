import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import { ErrorState, LoadingState } from "@/components/feedback/states";
import { Alert, Badge } from "@/components/ui/card";
import { DataTable } from "@/components/ui/data-table";
import { governanceService } from "@/services/governance-service";
import type { ProjectMemberItem } from "@/types/governance";

export function ProjectMembersPage() {
  const { projectId = "PRJ-DEMO-01" } = useParams();

  const query = useQuery({
    queryKey: ["admin", "project-members", projectId],
    queryFn: ({ signal }) => governanceService.listProjectMembers(projectId, signal),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-[var(--pm-text)]">Project Membership ({projectId})</h1>
        <p className="text-sm text-[var(--pm-text-muted)]">
          Project-level roles are separated from organization-level roles
        </p>
      </div>

      <Alert variant="info">
        A user&apos;s organization role is distinct from their project-specific role. Backend authorization validates
        project membership on every request.
      </Alert>

      {query.isLoading ? (
        <LoadingState message="Loading project members..." />
      ) : query.isError ? (
        <ErrorState description="Failed to load project members." />
      ) : (
        <DataTable<ProjectMemberItem>
          rows={query.data?.items || []}
          columns={[
            { key: "name", header: "Member", render: (m) => `${m.full_name} (${m.email})` },
            { key: "org_role", header: "Organization Role", render: (m) => <Badge>{m.organization_role}</Badge> },
            { key: "prj_role", header: "Project Role", render: (m) => <Badge variant="accent">{m.project_role}</Badge> },
          ]}
        />
      )}
    </div>
  );
}
