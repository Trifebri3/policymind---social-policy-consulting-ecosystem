import { useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Eye, FileText, Search, Upload, X } from "lucide-react";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Alert, Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { DataTable, Pagination } from "@/components/ui/data-table";
import { Drawer } from "@/components/ui/dialog";
import { Select } from "@/components/ui/select";
import { queryKeys, type NormalizedApiError } from "@/lib/api-client";
import { useTranslation } from "@/lib/i18n";
import { canPerformAction } from "@/lib/permissions";
import { documentService, validateDocumentFile } from "@/services/document-service";
import { useAuthStore } from "@/stores/auth-store";
import { useUiStore } from "@/stores/ui-store";
import type { DocumentSummaryItem } from "@/types/workspace";

export function DocumentRepositoryPage() {
  const user = useAuthStore((s) => s.user);
  const addToast = useUiStore((s) => s.addToast);
  const { bi } = useTranslation();
  const queryClient = useQueryClient();
  const canUpload = canPerformAction(user, "knowledge:write");

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [langFilter, setLangFilter] = useState("all");
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const docsQuery = useQuery({
    queryKey: queryKeys.documents(page, 20),
    queryFn: ({ signal }) => documentService.list(page, 20, signal),
  });

  const chunksQuery = useQuery({
    queryKey: ["document-chunks", selectedDocId],
    queryFn: ({ signal }) => documentService.getChunks(selectedDocId!, 1, 20, signal),
    enabled: Boolean(selectedDocId),
  });

  const uploadMutation = useMutation({
    mutationFn: async (file: File) => {
      const err = validateDocumentFile(file);
      if (err) throw new Error(err);
      abortRef.current = new AbortController();
      setUploadProgress(0);
      return documentService.uploadFile(file, setUploadProgress, abortRef.current.signal);
    },
    onSuccess: (res) => {
      setUploadError(null);
      setUploadProgress(null);
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      addToast({
        title: res.is_duplicate ? "Duplicate Document Detected" : "Document Uploaded",
        description: `${res.document.filename || res.document.document_id} (${res.document.chunk_count} chunks, ${res.document.extraction_status})`,
        variant: "success",
      });
    },
    onError: (err: Error | NormalizedApiError) => {
      setUploadProgress(null);
      const msg = err.message || bi("Gagal mengunggah dokumen.", "Upload failed.");
      setUploadError(msg);
      addToast({ title: bi("Unggah Gagal", "Upload Failed"), description: msg, variant: "error" });
    },
  });

  function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    setUploadError(null);
    uploadMutation.mutate(files[0]);
  }

  const filteredRows = (docsQuery.data?.items || []).filter((d) => {
    const matchSearch =
      !search ||
      (d.filename || "").toLowerCase().includes(search.toLowerCase()) ||
      d.document_id.toLowerCase().includes(search.toLowerCase());
    const matchLang = langFilter === "all" || d.language === langFilter;
    return matchSearch && matchLang;
  });

  const totalPages = docsQuery.data ? Math.max(1, Math.ceil(docsQuery.data.total / docsQuery.data.page_size)) : 1;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Gudang Dokumen", "Document Repository")}</h1>
        <p className="text-sm text-[var(--pm-text-muted)]">
          {bi(
            "Lapisan 01 (Sumber Mentah) — Unggah, validasi, dan periksa dokumen kebijakan (PDF, DOCX, TXT, CSV, XLSX, HTML, JSON)",
            "Layer 01 (Raw Source) — Upload, validate, and inspect policy documents (PDF, DOCX, TXT, CSV, XLSX, HTML, JSON)"
          )}
        </p>
      </div>

      {canUpload && (
        <Card>
          <CardHeader>
            <CardTitle>Document Upload Center</CardTitle>
            <CardDescription>
              Files are validated client-side and processed via Sprint 3A Document Intelligence. Image-only PDFs are
              flagged as requiring OCR.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {uploadError && <Alert variant="danger">{uploadError}</Alert>}
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragActive(false);
                handleFiles(e.dataTransfer.files);
              }}
              className={`rounded-[var(--pm-radius-lg)] border-2 border-dashed p-6 text-center transition-colors ${
                dragActive ? "border-[var(--pm-primary)] bg-[var(--pm-secondary)]" : "border-[var(--pm-border)]"
              }`}
            >
              <Upload className="h-7 w-7 mx-auto text-[var(--pm-primary)] mb-2" />
              <p className="text-sm font-medium text-[var(--pm-text)]">
                Drag & drop a document here, or choose a file
              </p>
              <p className="text-xs text-[var(--pm-text-muted)] mt-1">
                Supported: PDF, DOCX, TXT, CSV, XLSX, HTML, JSON (max 25 MB)
              </p>
              <label className="mt-3 inline-block">
                <input
                  type="file"
                  aria-label="Upload document file"
                  accept=".pdf,.docx,.txt,.csv,.xlsx,.html,.json"
                  className="sr-only"
                  onChange={(e) => handleFiles(e.target.files)}
                />
                <span className="inline-flex items-center justify-center rounded-[var(--pm-radius-md)] bg-[var(--pm-primary)] px-4 py-2 text-xs font-medium text-white cursor-pointer hover:bg-[var(--pm-primary-hover)]">
                  Select File
                </span>
              </label>
            </div>

            {uploadProgress !== null && (
              <div className="flex items-center gap-3">
                <div className="flex-1 h-2 rounded-full bg-[var(--pm-secondary)] overflow-hidden">
                  <div
                    className="h-full bg-[var(--pm-primary)] transition-all"
                    style={{ width: `${uploadProgress}%` }}
                  />
                </div>
                <span className="text-xs font-mono">{uploadProgress}%</span>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => abortRef.current?.abort()}
                  aria-label="Cancel upload"
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 absolute left-3 top-3 text-[var(--pm-text-muted)]" />
          <input
            aria-label="Search documents"
            placeholder="Search by filename or document ID..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full h-10 pl-9 pr-3 rounded-[var(--pm-radius-md)] border border-[var(--pm-border)] bg-[var(--pm-surface)] text-sm"
          />
        </div>
        <Select
          aria-label="Filter by language"
          value={langFilter}
          onChange={(e) => setLangFilter(e.target.value)}
          options={[
            { value: "all", label: "All Languages" },
            { value: "id", label: "Indonesian (id)" },
            { value: "en", label: "English (en)" },
            { value: "unknown", label: "Unknown" },
          ]}
        />
      </div>

      {docsQuery.isLoading ? (
        <LoadingState message="Loading documents..." />
      ) : docsQuery.isError ? (
        <ErrorState description="Unable to load documents from /api/v1/documents." onRetry={() => docsQuery.refetch()} />
      ) : filteredRows.length === 0 ? (
        <EmptyState title="No documents found" description="Upload a document or adjust your filters." />
      ) : (
        <>
          <DataTable<DocumentSummaryItem>
            rows={filteredRows}
            columns={[
              {
                key: "name",
                header: "Document",
                render: (d) => (
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-[var(--pm-primary)]" />
                    <div>
                      <p className="font-medium">{d.filename || d.document_id}</p>
                      <p className="text-xs text-[var(--pm-text-muted)]">{d.document_id}</p>
                    </div>
                  </div>
                ),
              },
              { key: "type", header: "Type", render: (d) => d.file_type.toUpperCase() },
              { key: "lang", header: "Language", render: (d) => d.language },
              {
                key: "extraction",
                header: "Extraction",
                render: (d) => (
                  <Badge variant={d.extraction_status === "extracted" ? "success" : "warning"}>
                    {d.extraction_status}
                  </Badge>
                ),
              },
              {
                key: "validation",
                header: "Validation",
                render: (d) => (
                  <Badge variant={d.validation_status === "approved" ? "success" : "default"}>
                    {d.validation_status}
                  </Badge>
                ),
              },
              {
                key: "actions",
                header: "Inspect",
                render: (d) => (
                  <Button size="sm" variant="ghost" onClick={() => setSelectedDocId(d.document_id)}>
                    <Eye className="h-4 w-4" />
                    Chunks
                  </Button>
                ),
              },
            ]}
          />
          <Pagination page={page} totalPages={totalPages} onPageChange={setPage} />
        </>
      )}

      <Drawer
        open={Boolean(selectedDocId)}
        onClose={() => setSelectedDocId(null)}
        title={`Document Chunks (${selectedDocId})`}
      >
        {chunksQuery.isLoading ? (
          <LoadingState message="Loading chunks..." />
        ) : chunksQuery.isError ? (
          <ErrorState description="Failed to load chunks." />
        ) : (
          <div className="space-y-3">
            {chunksQuery.data?.items.map((c) => (
              <div key={c.chunk_id} className="rounded border border-[var(--pm-border)] p-3 text-xs space-y-1">
                <div className="flex justify-between text-[var(--pm-text-muted)]">
                  <span>Chunk #{c.chunk_index}</span>
                  <span>{c.language}</span>
                </div>
                <p className="text-[var(--pm-text)]">{c.text}</p>
              </div>
            ))}
          </div>
        )}
      </Drawer>
    </div>
  );
}
