import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FolderKanban, Plus, Search } from "lucide-react";
import { useForm } from "react-hook-form";
import { Link, useParams } from "react-router-dom";
import { z } from "zod";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs } from "@/components/ui/data-table";
import { Dialog } from "@/components/ui/dialog";
import { Input, Textarea } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { useTranslation } from "@/lib/i18n";
import { canPerformAction } from "@/lib/permissions";
import { documentService } from "@/services/document-service";
import { projectService } from "@/services/project-service";
import { useAuthStore } from "@/stores/auth-store";
import { useUiStore } from "@/stores/ui-store";
import type { ProjectStatus } from "@/types/workspace";

const projectSchema = z.object({
  name: z.string().min(3, "Project name must be at least 3 characters."),
  code: z.string().min(2, "Project code is required."),
  domain: z.string().min(2),
  geographic_scope: z.string().min(2),
  project_manager: z.string().min(2),
  description: z.string().min(5),
  status: z.enum(["draft", "active", "on_hold", "completed", "archived"]),
});

type ProjectFormValues = z.infer<typeof projectSchema>;

export function ProjectsListPage() {
  const user = useAuthStore((s) => s.user);
  const addToast = useUiStore((s) => s.addToast);
  const { bi } = useTranslation();
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<ProjectStatus | "all">("all");
  const [createOpen, setCreateOpen] = useState(false);

  const projectsQuery = useQuery({
    queryKey: ["projects", { search, statusFilter }],
    queryFn: ({ signal }) => projectService.list({ search, status: statusFilter }, signal),
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ProjectFormValues>({
    resolver: zodResolver(projectSchema),
    defaultValues: { domain: "food_security", status: "active" },
  });

  const createMutation = useMutation({
    mutationFn: (vals: ProjectFormValues) =>
      projectService.create({
        ...vals,
        objectives: [],
        sdg_priorities: ["SDG 2"],
        start_date: new Date().toISOString().slice(0, 10),
        end_date: null,
        members: [user?.email || "analyst@institution.go.id"],
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      setCreateOpen(false);
      reset();
      addToast({ title: "Project created", variant: "success" });
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Proyek", "Projects")}</h1>
          <p className="text-sm text-[var(--pm-text-muted)]">
            {bi("Inisiatif instansi dan ruang kerja pengetahuan terstruktur", "Scoped institutional initiatives and knowledge workspaces")}
          </p>
        </div>
        {canPerformAction(user, "projects:write") && (
          <Button onClick={() => setCreateOpen(true)}>
            <Plus className="h-4 w-4" />
            {bi("Buat Proyek", "Create Project")}
          </Button>
        )}
      </div>

      {/* Projects List */}

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 absolute left-3 top-3 text-[var(--pm-text-muted)]" />
          <input
            aria-label="Search projects"
            placeholder="Search by project name, code, or region..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full h-10 pl-9 pr-3 rounded-[var(--pm-radius-md)] border border-[var(--pm-border)] bg-[var(--pm-surface)] text-sm"
          />
        </div>
        <Select
          aria-label="Filter by status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as ProjectStatus | "all")}
          options={[
            { value: "all", label: "All Statuses" },
            { value: "draft", label: "Draft" },
            { value: "active", label: "Active" },
            { value: "on_hold", label: "On Hold" },
            { value: "completed", label: "Completed" },
            { value: "archived", label: "Archived" },
          ]}
        />
      </div>

      {projectsQuery.isLoading ? (
        <LoadingState message="Loading projects..." />
      ) : projectsQuery.isError ? (
        <ErrorState description="Failed to load projects." onRetry={() => projectsQuery.refetch()} />
      ) : (projectsQuery.data?.items.length ?? 0) === 0 ? (
        <EmptyState
          title="No matching projects"
          description="Adjust your search filter or create a new institutional project."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {projectsQuery.data?.items.map((p) => (
            <Link key={p.id} to={`/app/projects/${p.id}`}>
              <Card className="h-full hover:border-[var(--pm-primary)] transition-colors">
                <CardHeader className="flex flex-row items-start justify-between gap-2">
                  <div className="flex items-start gap-2.5">
                    <FolderKanban className="h-5 w-5 text-[var(--pm-primary)] mt-0.5" />
                    <div>
                      <CardTitle>{p.name}</CardTitle>
                      <CardDescription>
                        {p.code} • {p.geographic_scope}
                      </CardDescription>
                    </div>
                  </div>
                  <Badge variant={p.status === "active" ? "success" : "default"}>{p.status}</Badge>
                </CardHeader>
                <CardContent className="space-y-3">
                  <p className="text-sm text-[var(--pm-text-muted)] line-clamp-2">{p.description}</p>
                  <div className="flex flex-wrap gap-1.5">
                    <Badge variant="default">{p.domain}</Badge>
                    {p.sdg_priorities.map((s) => (
                      <Badge key={s} variant="accent">{s}</Badge>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}

      <Dialog open={createOpen} onClose={() => setCreateOpen(false)} title="Create Project">
        <form onSubmit={handleSubmit((vals) => createMutation.mutate(vals))} className="space-y-3">
          <Input label="Project Name" error={errors.name?.message} {...register("name")} />
          <div className="grid grid-cols-2 gap-3">
            <Input label="Project Code" error={errors.code?.message} {...register("code")} />
            <Select
              label="Status"
              options={[
                { value: "draft", label: "Draft" },
                { value: "active", label: "Active" },
                { value: "on_hold", label: "On Hold" },
              ]}
              {...register("status")}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Input label="Domain" error={errors.domain?.message} {...register("domain")} />
            <Input label="Geographic Scope" error={errors.geographic_scope?.message} {...register("geographic_scope")} />
          </div>
          <Input label="Project Manager" error={errors.project_manager?.message} {...register("project_manager")} />
          <Textarea label="Description" error={errors.description?.message} {...register("description")} />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={isSubmitting || createMutation.isPending}>
              Create Project
            </Button>
          </div>
        </form>
      </Dialog>
    </div>
  );
}

export function ProjectDetailPage() {
  const { projectId = "" } = useParams();
  const [activeTab, setActiveTab] = useState("overview");

  const projectQuery = useQuery({
    queryKey: ["projects", "detail", projectId],
    queryFn: ({ signal }) => projectService.getById(projectId, signal),
    enabled: Boolean(projectId),
  });

  const docsQuery = useQuery({
    queryKey: ["documents", "project-tab"],
    queryFn: ({ signal }) => documentService.list(1, 10, signal),
    enabled: activeTab === "documents",
  });

  if (projectQuery.isLoading) return <LoadingState message="Loading project workspace..." />;
  if (projectQuery.isError || !projectQuery.data) {
    return <ErrorState description="Project not found or inaccessible." />;
  }

  const project = projectQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{project.name}</h1>
          <p className="text-sm text-[var(--pm-text-muted)]">
            {project.code} • {project.geographic_scope} • Manager: {project.project_manager}
          </p>
        </div>
        <Badge variant={project.status === "active" ? "success" : "default"}>{project.status}</Badge>
      </div>

      <Tabs
        activeKey={activeTab}
        onChange={setActiveTab}
        tabs={[
          { key: "overview", label: "Overview" },
          { key: "documents", label: "Documents" },
          { key: "knowledge", label: "Knowledge Base" },
          { key: "team", label: "Team" },
          { key: "activity", label: "Activity" },
        ]}
      />

      {activeTab === "overview" && (
        <Card>
          <CardHeader>
            <CardTitle>Project Overview</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <p>{project.description}</p>
            <p className="text-[var(--pm-text-muted)]">
              Timeline: {project.start_date || "Unscheduled"} — {project.end_date || "Ongoing"}
            </p>
          </CardContent>
        </Card>
      )}

      {activeTab === "documents" && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Project Documents</CardTitle>
            <Link to="/app/knowledge/documents">
              <Button size="sm" variant="outline">Open Document Repository</Button>
            </Link>
          </CardHeader>
          <CardContent>
            {docsQuery.isLoading ? (
              <LoadingState message="Loading documents..." />
            ) : (docsQuery.data?.items.length ?? 0) === 0 ? (
              <EmptyState title="No documents yet" description="Upload documents via the Document Repository." />
            ) : (
              <ul className="space-y-2 text-sm">
                {docsQuery.data?.items.map((d) => (
                  <li key={d.document_id} className="flex justify-between border-b border-[var(--pm-border)] pb-2">
                    <span>{d.filename || d.document_id}</span>
                    <Badge>{d.extraction_status}</Badge>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === "knowledge" && (
        <Card>
          <CardHeader>
            <CardTitle>Project Knowledge Base</CardTitle>
            <CardDescription>Navigate to Knowledge Review or Knowledge Explorer</CardDescription>
          </CardHeader>
          <CardContent className="flex gap-2">
            <Link to="/app/knowledge/review"><Button size="sm" variant="secondary">Knowledge Review</Button></Link>
            <Link to="/app/knowledge/explorer"><Button size="sm" variant="outline">Knowledge Explorer</Button></Link>
          </CardContent>
        </Card>
      )}

      {activeTab === "team" && (
        <Card>
          <CardHeader><CardTitle>Project Team</CardTitle></CardHeader>
          <CardContent>
            <ul className="space-y-1 text-sm">
              {project.members.map((m) => (
                <li key={m}>• {m}</li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}

      {activeTab === "activity" && (
        <Card>
          <CardHeader><CardTitle>Project Activity</CardTitle></CardHeader>
          <CardContent>
            <p className="text-sm text-[var(--pm-text-muted)]">
              Audit trail for project updates will appear here once backend activity logging is connected.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
