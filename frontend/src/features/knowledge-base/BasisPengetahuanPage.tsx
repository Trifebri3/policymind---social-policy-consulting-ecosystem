import { useState } from "react";
import { BookOpen, Building2, Globe, Layers } from "lucide-react";
import { Alert, Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs } from "@/components/ui/data-table";
import { DocumentRepositoryPage } from "@/features/knowledge-base/DocumentRepositoryPage";
import { ExtractionPipelinePage } from "@/features/knowledge-base/ExtractionPipelinePage";
import { KnowledgeExplorerPage } from "@/features/knowledge-base/KnowledgeExplorerPage";
import { KnowledgeReviewPage } from "@/features/knowledge-base/KnowledgeReviewPage";
import { useTranslation } from "@/lib/i18n";
import { organizationService } from "@/services/organization-service";
import { projectService } from "@/services/project-service";
import { useQuery } from "@tanstack/react-query";

export function BasisPengetahuanPage() {
  const { bi } = useTranslation();
  const [activeTab, setActiveTab] = useState("documents");

  const orgQuery = useQuery({
    queryKey: ["organization", "current"],
    queryFn: ({ signal }) => organizationService.getCurrent(signal),
  });

  const projectsQuery = useQuery({
    queryKey: ["projects", "kb"],
    queryFn: ({ signal }) => projectService.list({}, signal),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#ecfaf8] text-[#0f766e] border border-teal-200">
            <BookOpen className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-[#0b3b3c]">
              {bi("Basis Pengetahuan Organisasi", "Organizational Knowledge Base")}
            </h1>
            <p className="text-sm text-[#5b7876]">
              {bi(
                "Kelola profil NGO, data wilayah, dokumen, program, dan dataset agar PolicyMind memahami konteks organisasi Anda.",
                "Manage NGO profile, regional data, documents, programs, and datasets so PolicyMind understands your context."
              )}
            </p>
          </div>
        </div>
      </div>

      <Alert variant="info" title={bi("Alur Verifikasi Pengetahuan", "Knowledge Verification Flow")}>
        {bi(
          "Unggah Dokumen / Dataset → Ekstraksi Otomatis → Pemeriksaan Manusia → Pengetahuan Terpercaya. Dokumen baru tidak otomatis dianggap sebagai fakta tervalidasi sebelum disetujui.",
          "Upload → Extraction → Human Review → Trusted Knowledge. Newly uploaded sources remain unvalidated until reviewed."
        )}
      </Alert>

      <Tabs
        activeKey={activeTab}
        onChange={setActiveTab}
        tabs={[
          { key: "documents", label: bi("Dokumen & Dataset", "Documents & Datasets") },
          { key: "review", label: bi("Pemeriksaan & Persetujuan", "Human Review") },
          { key: "trusted", label: bi("Pengetahuan Terpercaya", "Trusted Knowledge") },
          { key: "extraction", label: bi("Status Ekstraksi", "Extraction Status") },
          { key: "context", label: bi("Profil NGO, Wilayah & Program", "NGO Profile, Regions & Programs") },
        ]}
      />

      {activeTab === "documents" && <DocumentRepositoryPage />}
      {activeTab === "review" && <KnowledgeReviewPage />}
      {activeTab === "trusted" && <KnowledgeExplorerPage />}
      {activeTab === "extraction" && <ExtractionPipelinePage />}

      {activeTab === "context" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Building2 className="h-4 w-4 text-[#0f766e]" />
                <CardTitle className="text-base">{bi("Profil NGO & Fokus Isu", "NGO Profile & Issue Focus")}</CardTitle>
              </div>
              <CardDescription>{orgQuery.data?.name}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <p className="text-[#5b7876]">{orgQuery.data?.description}</p>
              <div className="flex flex-wrap gap-1.5 pt-1">
                {(orgQuery.data?.primary_domains || []).map((d) => (
                  <Badge key={d}>{d}</Badge>
                ))}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Globe className="h-4 w-4 text-[#0f766e]" />
                <CardTitle className="text-base">{bi("Data Wilayah Kerja", "Working Regions")}</CardTitle>
              </div>
              <CardDescription>{orgQuery.data?.geographic_scope}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <p className="text-[#5b7876]">
                {bi("Wilayah prioritas digunakan otomatis saat Anda memulai analisis baru.", "Priority regions are automatically used as context in new analyses.")}
              </p>
              <div className="flex flex-wrap gap-1.5">
                {(orgQuery.data?.sdg_priorities || []).map((s) => (
                  <Badge key={s} variant="info">{s}</Badge>
                ))}
              </div>
            </CardContent>
          </Card>

          <Card className="md:col-span-2">
            <CardHeader>
              <div className="flex items-center gap-2">
                <Layers className="h-4 w-4 text-[#0f766e]" />
                <CardTitle className="text-base">{bi("Data Program Organisasi", "Organization Programs")}</CardTitle>
              </div>
              <CardDescription>{bi("Program berjalan dan terdahulu sebagai referensi pencocokan", "Active and past programs used for matching")}</CardDescription>
            </CardHeader>
            <CardContent className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {(projectsQuery.data?.items || []).map((p) => (
                <div key={p.id} className="rounded-xl border border-[var(--pm-border)] p-3">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-semibold text-[#0b3b3c]">{p.name}</p>
                    <Badge variant={p.status === "active" ? "success" : "default"}>{p.status}</Badge>
                  </div>
                  <p className="text-xs text-[#5b7876] mt-1">{p.geographic_scope} • {p.domain}</p>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
