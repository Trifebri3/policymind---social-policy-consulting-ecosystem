import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { MailPlus, Search, Shield } from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/card";
import { DataTable, Tabs } from "@/components/ui/data-table";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { useTranslation } from "@/lib/i18n";
import { canPerformAction } from "@/lib/permissions";
import { governanceService } from "@/services/governance-service";
import { useAuthStore } from "@/stores/auth-store";
import { useUiStore } from "@/stores/ui-store";
import type { InvitationItem, OrganizationMember } from "@/types/governance";

const inviteSchema = z.object({
  email: z.string().email("Enter a valid institutional email."),
  role: z.string().min(2),
});

export function MembersPage() {
  const user = useAuthStore((s) => s.user);
  const addToast = useUiStore((s) => s.addToast);
  const { bi } = useTranslation();
  const queryClient = useQueryClient();
  const orgId = user?.organization.id || "ORG-DEMO-01";
  const canManage = canPerformAction(user, "admin:write") || canPerformAction(user, "members.manage");

  const [tab, setTab] = useState("members");
  const [search, setSearch] = useState("");
  const [inviteOpen, setInviteOpen] = useState(false);

  const membersQuery = useQuery({
    queryKey: ["admin", "members", orgId],
    queryFn: ({ signal }) => governanceService.listMembers(orgId, signal),
  });

  const invitationsQuery = useQuery({
    queryKey: ["admin", "invitations", orgId],
    queryFn: ({ signal }) => governanceService.listInvitations(orgId, signal),
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<{ email: string; role: string }>({
    resolver: zodResolver(inviteSchema),
    defaultValues: { role: "researcher_analyst" },
  });

  const inviteMut = useMutation({
    mutationFn: (vals: { email: string; role: string }) =>
      governanceService.createInvitation(orgId, {
        email: vals.email,
        role: vals.role,
        project_ids: [],
        invited_by: user?.email || "admin",
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin", "invitations"] });
      setInviteOpen(false);
      reset();
      addToast({ title: "Invitation created", variant: "success" });
    },
  });

  const revokeMut = useMutation({
    mutationFn: (id: string) => governanceService.revokeInvitation(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin", "invitations"] });
      addToast({ title: "Invitation revoked", variant: "info" });
    },
  });

  const roleMut = useMutation({
    mutationFn: ({ memberId, role }: { memberId: string; role: string }) =>
      governanceService.updateMemberRole(memberId, role, user?.roles[0] || "viewer"),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin", "members"] });
      addToast({ title: "Member role updated", variant: "success" });
    },
  });

  const filteredMembers = (membersQuery.data?.items || []).filter(
    (m) =>
      !search ||
      m.full_name.toLowerCase().includes(search.toLowerCase()) ||
      m.email.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Anggota Organisasi", "Organization Members")}</h1>
          <p className="text-sm text-[var(--pm-text-muted)]">
            {bi("Kelola keanggotaan instansi, peran, dan undangan tertunda", "Manage institutional memberships, roles, and pending invitations")}
          </p>
        </div>
        {canManage && (
          <Button onClick={() => setInviteOpen(true)}>
            <MailPlus className="h-4 w-4" />
            {bi("Undang Anggota", "Invite Member")}
          </Button>
        )}
      </div>

      {/* Governance members table */}

      <Tabs
        activeKey={tab}
        onChange={setTab}
        tabs={[
          { key: "members", label: `${bi("Anggota", "Members")} (${membersQuery.data?.items.length ?? 0})` },
          { key: "invitations", label: `${bi("Undangan", "Invitations")} (${invitationsQuery.data?.items.length ?? 0})` },
        ]}
      />

      {tab === "members" ? (
        <>
          <div className="relative max-w-md">
            <Search className="h-4 w-4 absolute left-3 top-3 text-[var(--pm-text-muted)]" />
            <input
              aria-label="Search members"
              placeholder="Search by name or email..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full h-10 pl-9 pr-3 rounded-[var(--pm-radius-md)] border border-[var(--pm-border)] bg-[var(--pm-surface)] text-sm"
            />
          </div>

          {membersQuery.isLoading ? (
            <LoadingState message="Loading members..." />
          ) : membersQuery.isError ? (
            <ErrorState description="Failed to load members." />
          ) : (
            <DataTable<OrganizationMember>
              rows={filteredMembers}
              columns={[
                {
                  key: "name",
                  header: "Member",
                  render: (m) => (
                    <div>
                      <p className="font-medium">{m.full_name}</p>
                      <p className="text-xs text-[var(--pm-text-muted)]">{m.email}</p>
                    </div>
                  ),
                },
                {
                  key: "role",
                  header: "Organization Role",
                  render: (m) =>
                    canManage ? (
                      <Select
                        aria-label={`Role for ${m.email}`}
                        value={m.role}
                        onChange={(e) => roleMut.mutate({ memberId: m.user_id, role: e.target.value })}
                        options={[
                          { value: "organization_admin", label: "Organization Admin" },
                          { value: "project_manager", label: "Project Manager" },
                          { value: "researcher_analyst", label: "Researcher / Analyst" },
                          { value: "reviewer", label: "Reviewer" },
                          { value: "viewer", label: "Viewer" },
                        ]}
                      />
                    ) : (
                      <Badge>{m.role}</Badge>
                    ),
                },
                {
                  key: "projects",
                  header: "Projects",
                  render: (m) => m.project_ids.length,
                },
                {
                  key: "status",
                  header: "Status",
                  render: (m) => (
                    <Badge variant={m.status === "active" ? "success" : "warning"}>{m.status}</Badge>
                  ),
                },
              ]}
            />
          )}
        </>
      ) : (invitationsQuery.data?.items.length ?? 0) === 0 ? (
        <EmptyState title="No invitations" description="Invite institutional members by email." />
      ) : (
        <DataTable<InvitationItem>
          rows={invitationsQuery.data?.items || []}
          columns={[
            { key: "email", header: "Email", render: (i) => i.email },
            { key: "role", header: "Role", render: (i) => <Badge>{i.role}</Badge> },
            { key: "status", header: "Status", render: (i) => <Badge variant="warning">{i.status}</Badge> },
            {
              key: "actions",
              header: "Actions",
              render: (i) =>
                canManage && i.status === "invited" ? (
                  <Button size="sm" variant="destructive" onClick={() => revokeMut.mutate(i.invitation_id)}>
                    Revoke
                  </Button>
                ) : (
                  "—"
                ),
            },
          ]}
        />
      )}

      <Dialog open={inviteOpen} onClose={() => setInviteOpen(false)} title="Invite Institutional Member">
        <form onSubmit={handleSubmit((v) => inviteMut.mutate(v))} className="space-y-4">
          <Input label="Email Address" type="email" error={errors.email?.message} {...register("email")} />
          <Select
            label="Initial Role"
            options={[
              { value: "researcher_analyst", label: "Researcher / Analyst" },
              { value: "reviewer", label: "Reviewer" },
              { value: "project_manager", label: "Project Manager" },
              { value: "viewer", label: "Viewer" },
              { value: "organization_admin", label: "Organization Admin" },
            ]}
            {...register("role")}
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setInviteOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={inviteMut.isPending}>
              <Shield className="h-4 w-4" />
              Send Invitation
            </Button>
          </div>
        </form>
      </Dialog>
    </div>
  );
}
