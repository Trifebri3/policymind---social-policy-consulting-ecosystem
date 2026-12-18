import { ArrowRight, BookOpen, FileText, FolderKanban, MessageSquare, Sparkles } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Skeleton } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { queryKeys } from "@/lib/api-client";
import { useTranslation } from "@/lib/i18n";
import { conversationService } from "@/services/conversation-service";
import { documentService } from "@/services/document-service";
import { fetchHealthStatus } from "@/services/health-service";
import { organizationService } from "@/services/organization-service";
import { projectService } from "@/services/project-service";
import { useAuthStore } from "@/stores/auth-store";

export function OverviewPage() {
  const user = useAuthStore((s) => s.user);
  const { bi } = useTranslation();

  const healthQuery = useQuery({
    queryKey: queryKeys.health,
    queryFn: ({ signal }) => fetchHealthStatus(signal),
  });

  const orgQuery = useQuery({
    queryKey: ["organization", "current"],
    queryFn: ({ signal }) => organizationService.getCurrent(signal),
  });

  const convQuery = useQuery({
    queryKey: ["conversations", "recent"],
    queryFn: () => conversationService.list({ status: "active", page: 1, pageSize: 5 }),
  });

  const projectsQuery = useQuery({
    queryKey: ["projects", "dashboard"],
    queryFn: ({ signal }) => projectService.list({}, signal),
  });

  const docsQuery = useQuery({
    queryKey: queryKeys.documents(1, 5),
    queryFn: ({ signal }) => documentService.list(1, 5, signal),
  });

  const orgName = orgQuery.data?.name || user?.organization.name || "PolicyMind Workspace";

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Greeting & Organization Identity */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#0b3b3c]">
            {bi("Selamat datang,", "Welcome,")} {user?.full_name || "Rekan"}
          </h1>
          <p className="text-sm text-[#5b7876] mt-0.5">{orgName}</p>
        </div>
        <div className="flex items-center gap-2">
          {healthQuery.isLoading ? (
            <Badge variant="default">{bi("Memeriksa Sistem...", "Checking System...")}</Badge>
          ) : healthQuery.isError ? (
            <Badge variant="danger">{bi("Server Offline", "Server Offline")}</Badge>
          ) : (
            <Badge variant="success">{bi("Sistem Siap", "System Ready")}</Badge>
          )}
        </div>
      </div>

      {/* Primary Hero Action — One Entry Point */}
      <Card className="border-teal-200 bg-gradient-to-r from-white via-[#f3fbf9] to-[#e6f7f5] shadow-[var(--pm-shadow-md)]">
        <CardContent className="p-6 sm:p-8 flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <div className="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1 text-xs font-semibold text-[#0f766e] border border-teal-200/80">
              <Sparkles className="h-3.5 w-3.5" />
              {bi("Satu Pintu • Satu Alur Kerja", "One Entry Point • One Guided Workflow")}
            </div>
            <h2 className="text-xl sm:text-2xl font-bold text-[#0b3b3c]">
              {bi(
                "Dari persoalan lapangan menjadi keputusan dan dokumen program.",
                "Turn field challenges into evidence-grounded decisions and program documents."
              )}
            </h2>
            <p className="text-sm text-[#5b7876] leading-relaxed">
              {bi(
                "Ceritakan isu yang dihadapi atau unggah dokumen pendukung. PolicyMind akan membantu memetakan akar masalah, merancang program, dan menyusun draft dokumen siap tinjau.",
                "Describe the issue or attach supporting documents. PolicyMind maps root causes, designs program options, and prepares review-ready documents."
              )}
            </p>
          </div>

          <div className="flex flex-col sm:flex-row gap-3 shrink-0">
            <Link to="/app/assistant">
              <Button size="lg" className="w-full sm:w-auto px-6">
                <MessageSquare className="h-5 w-5" />
                {bi("Mulai Analisis", "Start Analysis")}
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link to="/app/knowledge">
              <Button variant="outline" size="lg" className="w-full sm:w-auto bg-white">
                <BookOpen className="h-4 w-4" />
                {bi("Basis Pengetahuan", "Knowledge Base")}
              </Button>
            </Link>
          </div>
        </CardContent>
      </Card>

      {/* Focused Actionable Worklists */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* 1. Ongoing & Recent Analyses */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <div>
              <CardTitle className="text-base">{bi("Analisis Terakhir", "Recent Analyses")}</CardTitle>
              <CardDescription className="text-xs">
                {bi("Lanjutkan pekerjaan yang sedang berjalan", "Resume ongoing or recent work")}
              </CardDescription>
            </div>
            <MessageSquare className="h-4 w-4 text-[#0f766e]" />
          </CardHeader>
          <CardContent className="space-y-2.5">
            {convQuery.isLoading ? (
              <Skeleton className="h-20 w-full" />
            ) : (convQuery.data?.items.length ?? 0) === 0 ? (
              <p className="text-xs text-[#5b7876] py-3">
                {bi("Belum ada analisis. Klik Mulai Analisis untuk memulai.", "No analyses yet. Click Start Analysis to begin.")}
              </p>
            ) : (
              convQuery.data?.items.slice(0, 4).map((c) => (
                <Link
                  key={c.conversation_id}
                  to={`/app/assistant?conv=${c.conversation_id}`}
                  className="block rounded-xl border border-[var(--pm-border)] p-3 hover:border-teal-300 hover:bg-[#f2fbf9] transition-all"
                >
                  <p className="text-sm font-semibold text-[#0f2928] line-clamp-1">{c.title}</p>
                  <div className="mt-1 flex items-center justify-between text-[11px] text-[#5b7876]">
                    <span>{c.active_run_id ? bi("Hasil tersedia", "Results ready") : bi("Tahap awal", "Draft")}</span>
                    {c.workflow_status && (
                      <Badge variant={c.workflow_status === "completed" ? "success" : "default"}>
                        {c.workflow_status}
                      </Badge>
                    )}
                  </div>
                </Link>
              ))
            )}
          </CardContent>
        </Card>

        {/* 2. My Programs */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <div>
              <CardTitle className="text-base">{bi("Program Saya", "My Programs")}</CardTitle>
              <CardDescription className="text-xs">
                {bi("Program aktif & perlu ditinjau", "Active & pending programs")}
              </CardDescription>
            </div>
            <FolderKanban className="h-4 w-4 text-[#0f766e]" />
          </CardHeader>
          <CardContent className="space-y-2.5">
            {projectsQuery.data?.items.slice(0, 4).map((p) => (
              <Link
                key={p.id}
                to={`/app/projects/${p.id}`}
                className="flex items-center justify-between gap-2 rounded-xl border border-[var(--pm-border)] p-3 hover:border-teal-300 hover:bg-[#f2fbf9] transition-all"
              >
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-[#0f2928] truncate">{p.name}</p>
                  <p className="text-xs text-[#5b7876] truncate">{p.geographic_scope}</p>
                </div>
                <Badge variant={p.status === "active" ? "success" : "default"}>{p.status}</Badge>
              </Link>
            ))}
          </CardContent>
        </Card>

        {/* 3. Recent Documents */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <div>
              <CardTitle className="text-base">{bi("Dokumen Terbaru", "Recent Documents")}</CardTitle>
              <CardDescription className="text-xs">
                {bi("Sumber pengetahuan organisasi", "Organizational knowledge sources")}
              </CardDescription>
            </div>
            <FileText className="h-4 w-4 text-[#0f766e]" />
          </CardHeader>
          <CardContent className="space-y-2.5">
            {docsQuery.isLoading ? (
              <Skeleton className="h-20 w-full" />
            ) : (docsQuery.data?.items.length ?? 0) === 0 ? (
              <p className="text-xs text-[#5b7876] py-3">
                {bi("Belum ada dokumen di Basis Pengetahuan.", "No documents in Knowledge Base yet.")}
              </p>
            ) : (
              docsQuery.data?.items.slice(0, 4).map((d) => (
                <Link
                  key={d.document_id}
                  to="/app/knowledge"
                  className="flex items-center justify-between gap-2 rounded-xl border border-[var(--pm-border)] p-3 hover:border-teal-300 hover:bg-[#f2fbf9] transition-all"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-[#0f2928] truncate">{d.filename || d.document_id}</p>
                    <p className="text-xs text-[#5b7876]">
                      {d.file_type.toUpperCase()} • {d.extraction_status}
                    </p>
                  </div>
                  <Badge variant={d.validation_status === "approved" ? "success" : "warning"}>
                    {d.validation_status}
                  </Badge>
                </Link>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
