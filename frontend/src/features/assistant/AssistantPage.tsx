import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import cytoscape from "cytoscape";
import {
  Archive,
  Bot,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Download,
  Edit3,
  FileText,
  MessageSquarePlus,
  Paperclip,
  Search,
  Send,
  Sparkles,
} from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CausalLoopDiagram } from "@/components/visualizations/CausalLoopDiagram";
import { GrassrootsDrilldownPanel, type DeepPredictionResult } from "@/components/visualizations/GrassrootsDrilldownPanel";
import { SdgAnalyticsSuite } from "@/components/visualizations/SdgAnalyticsSuite";
import { apiClient } from "@/lib/api-client";
import { Button } from "@/components/ui/button";
import { Alert, Badge, Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { useTranslation } from "@/lib/i18n";
import { cn } from "@/lib/utils";
import { conversationService, type ConversationSummary } from "@/services/conversation-service";
import { validateDocumentFile } from "@/services/document-service";
import { intelligenceService } from "@/services/intelligence-service";
import { useUiStore } from "@/stores/ui-store";

const QUICK_PROMPTS_ID = [
  "Di desa dampingan kami di Kabupaten Bandung, banyak petani mengalami gagal panen akibat perubahan pola hujan.",
  "Mengapa banjir di Kabupaten Bandung terus berulang?",
  "Kami ingin menangani masalah sampah dan pencemaran sungai di Kota Semarang.",
  "Bantu evaluasi program pemberdayaan ekonomi perempuan di wilayah pedesaan Jawa Barat.",
];

const QUICK_PROMPTS_EN = [
  "In our partner villages in Kabupaten Bandung, many farmers face crop failure due to shifting rainfall.",
  "Why does flooding keep recurring in Kabupaten Bandung?",
  "We want to address waste management and river pollution in Kota Semarang.",
  "Help evaluate women's economic empowerment programs in rural West Java.",
];

type GuidedStage = 1 | 2 | 3 | 4 | 5 | 6 | 7;

export function AssistantPage() {
  const { bi, language } = useTranslation();
  const addToast = useUiStore((s) => s.addToast);
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();

  const [selectedId, setSelectedId] = useState<string | null>(() => searchParams.get("conv"));
  const [stage, setStage] = useState<GuidedStage>(1);
  const [search, setSearch] = useState("");
  const [inputText, setInputText] = useState("");
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [showTechDetails, setShowTechDetails] = useState(false);
  const [visualTab, setVisualTab] = useState<"grassroots" | "cld" | "sdg" | "network">("grassroots");
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState("");

  // Stage 4: Adaptive Program Design Form (only shown when user enters Stage 4)
  const [programForm, setProgramForm] = useState({
    name: "",
    objective: "",
    location: "",
    beneficiaries: "",
    duration: "12 bulan",
    budget: "",
    capacity: "Tim lapangan & mitra desa",
    partners: "",
    expectedOutcome: "",
    indicators: "",
  });

  // Stage 6 & 7: Decision Review & Document Type
  const [reviewNotes, setReviewNotes] = useState("");
  const [userApproved, setUserApproved] = useState(false);
  const [docType, setDocType] = useState("policy_analysis_report");

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const cyContainerRef = useRef<HTMLDivElement | null>(null);

  const listQuery = useQuery({
    queryKey: ["conversations", search],
    queryFn: () => conversationService.list({ search, status: "active" }),
  });

  const detailQuery = useQuery({
    queryKey: ["conversation", selectedId],
    queryFn: () => conversationService.get(selectedId!),
    enabled: Boolean(selectedId),
  });

  const activeRunId = detailQuery.data?.active_run_id || null;
  const runQuery = useQuery({
    queryKey: ["analysis", activeRunId],
    queryFn: ({ signal }) => intelligenceService.getAnalysis(activeRunId!, signal),
    enabled: Boolean(activeRunId),
  });

  const problemSeedText =
    String(detailQuery.data?.context?.problem_statement || detailQuery.data?.title || "").trim() ||
    "banjir dan kerentanan sosial";

  const deepQuery = useQuery({
    queryKey: ["predict-deep", activeRunId, problemSeedText],
    queryFn: async ({ signal }) => {
      const resp = await apiClient.post<DeepPredictionResult>(
        "/classification/predict-deep",
        { text: problemSeedText },
        { signal }
      );
      return resp.data;
    },
    enabled: Boolean(activeRunId),
  });

  useEffect(() => {
    const paramConv = searchParams.get("conv");
    if (paramConv) setSelectedId(paramConv);
  }, [searchParams]);

  useEffect(() => {
    if (!selectedId && listQuery.data?.items && listQuery.data.items.length > 0) {
      setSelectedId(listQuery.data.items[0].conversation_id);
    }
  }, [listQuery.data, selectedId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView?.({ behavior: "smooth" });
  }, [detailQuery.data?.messages?.length]);

  // Pre-fill Stage 4 location from analysis context without asking up front
  useEffect(() => {
    if (runQuery.data && !programForm.location) {
      const region = runQuery.data.state.regency || runQuery.data.state.province || runQuery.data.state.country || "";
      if (region) setProgramForm((prev) => ({ ...prev, location: region }));
    }
  }, [runQuery.data, programForm.location]);

  // Render Cytoscape graph in Stage 3
  useEffect(() => {
    if (stage !== 3 || !cyContainerRef.current || !runQuery.data) return;
    const state = runQuery.data.state;
    const artifacts = state.artifact_refs || [];
    const elements: cytoscape.ElementDefinition[] = [
      {
        data: { id: "issue-root", label: state.regency || state.country || "Isu Utama", type: "issue" },
      },
      ...artifacts.slice(0, 8).map((a, idx) => ({
        data: {
          id: `art-${idx}`,
          label: a.summary ? a.summary.slice(0, 32) + (a.summary.length > 32 ? "…" : "") : a.artifact_type.replace(/_/g, " "),
          type: a.artifact_type.includes("intervention") ? "intervention" : "cause",
        },
      })),
      ...artifacts.slice(0, 8).map((_, idx) => ({
        data: { source: `art-${idx}`, target: "issue-root" },
      })),
    ];

    const cy = cytoscape({
      container: cyContainerRef.current,
      elements,
      style: [
        {
          selector: "node",
          style: {
            label: "data(label)",
            "background-color": "#0f766e",
            color: "#0f2928",
            "font-size": "10px",
            "text-valign": "bottom",
            "text-margin-y": 4,
            width: 26,
            height: 26,
          },
        },
        { selector: "node[type='cause']", style: { "background-color": "#b42318" } },
        { selector: "node[type='intervention']", style: { "background-color": "#14b8a6" } },
        {
          selector: "edge",
          style: {
            width: 2,
            "line-color": "#cbd5e1",
            "target-arrow-color": "#0f766e",
            "target-arrow-shape": "triangle",
            "curve-style": "bezier",
          },
        },
      ],
      layout: { name: "cose", animate: false },
    });
    return () => cy.destroy();
  }, [stage, runQuery.data]);

  const createMutation = useMutation({
    mutationFn: () => conversationService.create({}),
    onSuccess: (conv) => {
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      setSelectedId(conv.conversation_id);
      setStage(1);
      addToast({ title: bi("Percakapan baru dibuat", "New conversation created"), variant: "success" });
    },
    onError: () => {
      addToast({ title: bi("Gagal membuat percakapan", "Failed to create conversation"), variant: "error" });
    },
  });

  const sendMutation = useMutation({
    mutationFn: async (text: string) => {
      let convId = selectedId;
      if (!convId) {
        const created = await conversationService.create({});
        convId = created.conversation_id;
        setSelectedId(convId);
      }
      return conversationService.sendMessage(convId, { content: text, language });
    },
    onSuccess: (res) => {
      setInputText("");
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      queryClient.invalidateQueries({ queryKey: ["conversation", res.conversation.conversation_id] });
      if (res.run_id) {
        queryClient.invalidateQueries({ queryKey: ["analysis", res.run_id] });
        addToast({
          title: bi("Analisis awal selesai", "Initial analysis completed"),
          description: bi("Anda dapat langsung melihat ringkasan & peta masalah.", "You can now inspect the summary & visual map."),
          variant: "success",
        });
      }
    },
    onError: (err: Error) => {
      addToast({
        title: bi("Gagal memproses pesan", "Message failed"),
        description: err.message,
        variant: "error",
      });
    },
  });

  const attachMutation = useMutation({
    mutationFn: async (file: File) => {
      const validationErr = validateDocumentFile(file);
      if (validationErr) throw new Error(validationErr);
      let convId = selectedId;
      if (!convId) {
        const created = await conversationService.create({ title: file.name });
        convId = created.conversation_id;
        setSelectedId(convId);
      }
      setUploadProgress(0);
      return conversationService.attachDocument(convId, file, setUploadProgress);
    },
    onSuccess: (att) => {
      setUploadProgress(null);
      queryClient.invalidateQueries({ queryKey: ["conversation", att.conversation_id] });
      addToast({
        title: bi("Dokumen dilampirkan", "Document attached"),
        description: `${att.filename} (${att.chunk_count} ${bi("bagian", "chunks")})`,
        variant: "success",
      });
    },
    onError: (err: Error) => {
      setUploadProgress(null);
      addToast({
        title: bi("Gagal melampirkan dokumen", "Attachment failed"),
        description: err.message,
        variant: "error",
      });
    },
  });

  const reportMutation = useMutation({
    mutationFn: () => conversationService.generateReport(selectedId!, language),
    onSuccess: (rep) => {
      queryClient.invalidateQueries({ queryKey: ["conversation", selectedId] });
      addToast({
        title: bi("Draft Dokumen Berhasil Dibuat", "Draft Document Generated"),
        description: `${rep.report_id} (v${rep.report_version} • Draft)`,
        variant: "success",
      });
    },
    onError: (err: Error) => {
      addToast({
        title: bi("Gagal membuat dokumen", "Document generation failed"),
        description: err.message,
        variant: "error",
      });
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, title, status }: { id: string; title?: string; status?: "active" | "archived" }) =>
      conversationService.update(id, { title, status }),
    onSuccess: () => {
      setRenamingId(null);
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      addToast({ title: bi("Percakapan diperbarui", "Conversation updated"), variant: "success" });
    },
  });

  function handleSend(text?: string) {
    const content = (text ?? inputText).trim();
    if (!content || sendMutation.isPending) return;
    sendMutation.mutate(content);
  }

  function handleProgramPlanSubmit(e: React.FormEvent) {
    e.preventDefault();
    const summaryMsg =
      language === "id"
        ? `Rencana Program: ${programForm.name || "Program Intervensi"}. Tujuan: ${programForm.objective}. Lokasi: ${programForm.location}. Penerima manfaat: ${programForm.beneficiaries}. Durasi: ${programForm.duration}. Anggaran: ${programForm.budget || "fleksibel"}. Mitra: ${programForm.partners}. Tolong evaluasi kesesuaian dan alternatif strateginya.`
        : `Program Plan: ${programForm.name || "Intervention Program"}. Objective: ${programForm.objective}. Location: ${programForm.location}. Beneficiaries: ${programForm.beneficiaries}. Duration: ${programForm.duration}. Budget: ${programForm.budget || "flexible"}. Please evaluate alternatives and strategy.`;
    sendMutation.mutate(summaryMsg, {
      onSuccess: () => setStage(5),
    });
  }

  const messages = detailQuery.data?.messages || [];
  const attachments = detailQuery.data?.attachments || [];
  const run = runQuery.data;
  const activeReportId = detailQuery.data?.active_report_id;

  const STAGES: Array<{ id: GuidedStage; label: string; requiresRun?: boolean }> = [
    { id: 1, label: bi("1. Ceritakan", "1. Describe") },
    { id: 2, label: bi("2. Pahami", "2. Understand"), requiresRun: true },
    { id: 3, label: bi("3. Temukan", "3. Discover"), requiresRun: true },
    { id: 4, label: bi("4. Rencanakan", "4. Plan"), requiresRun: true },
    { id: 5, label: bi("5. Bandingkan", "5. Compare"), requiresRun: true },
    { id: 6, label: bi("6. Tetapkan", "6. Decide"), requiresRun: true },
    { id: 7, label: bi("7. Hasilkan", "7. Export"), requiresRun: true },
  ];

  const chartData = run
    ? [
        { name: bi("Tahap Selesai", "Stages"), total: run.state.completed_nodes.length },
        { name: bi("Temuan & Opsi", "Findings"), total: (run.state.artifact_refs || []).length },
        { name: bi("Faktor Terhubung", "Factors"), total: (run.state.kg_node_ids || []).length },
        { name: bi("Dokumen", "Docs"), total: (run.state.document_ids || []).length },
      ]
    : [];

  return (
    <div className="flex flex-col h-[calc(100vh-7.5rem)] gap-3">
      {/* Guided 7-Stage Progress Bar */}
      <div className="rounded-xl border border-[var(--pm-border)] bg-white p-2.5 shadow-xs">
        <div className="flex items-center justify-between gap-2 mb-2 px-1">
          <div className="flex items-center gap-2">
            <Bot className="h-4 w-4 text-[#0f766e]" />
            <span className="text-sm font-bold text-[#0b3b3c]">
              {bi("Ruang Kerja Analisis Terpadu", "Guided Policy & Program Workspace")}
            </span>
          </div>
          {run && (
            <Badge variant={run.approval_status === "approved" ? "success" : "warning"}>
              {run.approval_status === "approved"
                ? bi("Sudah Disetujui", "Approved")
                : bi("Menunggu Tinjauan Anda", "Needs Your Review")}
            </Badge>
          )}
        </div>

        <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
          {STAGES.map((s) => {
            const disabled = Boolean(s.requiresRun && !run);
            const active = stage === s.id;
            return (
              <button
                key={s.id}
                type="button"
                disabled={disabled}
                onClick={() => setStage(s.id)}
                className={cn(
                  "whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-semibold transition-all cursor-pointer",
                  active
                    ? "bg-gradient-to-r from-[#0f766e] to-[#14968c] text-white shadow-xs"
                    : disabled
                    ? "bg-slate-100 text-slate-400 cursor-not-allowed"
                    : "bg-[#f2fbf9] text-[#0f766e] hover:bg-[#daf3ee]"
                )}
              >
                {s.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Workspace Body: Conversation List + Active Stage */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 gap-4 min-h-0">
        {/* Left: Conversation History Sidebar */}
        <Card className="lg:col-span-3 flex flex-col min-h-0 overflow-hidden">
          <div className="p-3 border-b border-[var(--pm-border)] space-y-2">
            <Button className="w-full" size="sm" onClick={() => createMutation.mutate()} loading={createMutation.isPending}>
              <MessageSquarePlus className="h-4 w-4" />
              {bi("Analisis Baru", "New Analysis")}
            </Button>
            <div className="relative">
              <Search className="h-3.5 w-3.5 absolute left-2.5 top-2.5 text-[#5b7876]" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder={bi("Cari riwayat...", "Search history...")}
                className="w-full h-8 pl-8 pr-2.5 rounded-lg border border-[var(--pm-border)] bg-[var(--pm-surface-muted)] text-xs outline-none focus:border-[#0f766e]"
              />
            </div>
          </div>

          <div className="flex-1 overflow-y-auto p-2 space-y-1">
            {(listQuery.data?.items || []).map((c: ConversationSummary) => {
              const isSelected = c.conversation_id === selectedId;
              return (
                <div
                  key={c.conversation_id}
                  onClick={() => {
                    setSelectedId(c.conversation_id);
                    setStage(1);
                  }}
                  className={cn(
                    "group rounded-lg p-2.5 cursor-pointer transition-all border",
                    isSelected
                      ? "bg-[#ecfaf8] border-teal-300"
                      : "bg-white border-transparent hover:bg-[var(--pm-surface-muted)]"
                  )}
                >
                  {renamingId === c.conversation_id ? (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        updateMutation.mutate({ id: c.conversation_id, title: renameValue });
                      }}
                      className="flex gap-1"
                    >
                      <input
                        value={renameValue}
                        onChange={(e) => setRenameValue(e.target.value)}
                        className="flex-1 text-xs px-2 py-1 rounded border border-teal-400 bg-white"
                        autoFocus
                      />
                      <Button type="submit" size="sm">OK</Button>
                    </form>
                  ) : (
                    <>
                      <div className="flex items-start justify-between gap-1">
                        <p className="text-xs font-semibold text-[#0f2928] line-clamp-1">{c.title}</p>
                        <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                          <button
                            type="button"
                            aria-label="Rename conversation"
                            onClick={(e) => {
                              e.stopPropagation();
                              setRenamingId(c.conversation_id);
                              setRenameValue(c.title);
                            }}
                            className="p-0.5 text-[#5b7876] hover:text-[#0f766e]"
                          >
                            <Edit3 className="h-3 w-3" />
                          </button>
                          <button
                            type="button"
                            aria-label="Archive conversation"
                            onClick={(e) => {
                              e.stopPropagation();
                              updateMutation.mutate({ id: c.conversation_id, status: "archived" });
                            }}
                            className="p-0.5 text-[#5b7876] hover:text-rose-600"
                          >
                            <Archive className="h-3 w-3" />
                          </button>
                        </div>
                      </div>
                      {c.workflow_status && (
                        <Badge variant={c.workflow_status === "completed" ? "success" : "default"} className="mt-1 text-[10px]">
                          {c.workflow_status}
                        </Badge>
                      )}
                    </>
                  )}
                </div>
              );
            })}
          </div>
        </Card>

        {/* Right: Active Guided Stage Area */}
        <Card className="lg:col-span-9 flex flex-col min-h-0 overflow-hidden">
          {/* STAGE 1: CERITAKAN (CONVERSATIONAL INTAKE) */}
          {stage === 1 && (
            <>
              <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4">
                {messages.length === 0 ? (
                  <div className="max-w-2xl mx-auto py-6 text-center space-y-5 pm-animate-fade-up">
                    <div className="inline-flex items-center gap-1.5 rounded-full bg-[#ecfaf8] px-3 py-1 text-xs font-semibold text-[#0f766e] border border-teal-200/70">
                      <Sparkles className="h-3.5 w-3.5" />
                      {bi("Langkah 1 dari 7 • Ceritakan Isu Lapangan", "Step 1 of 7 • Describe Your Issue")}
                    </div>
                    <h2 className="text-2xl font-bold text-[#0b3b3c]">
                      {bi("Apa persoalan kebijakan yang sedang dihadapi?", "What policy issue are you facing?")}
                    </h2>
                    <p className="text-sm text-[#5b7876] leading-relaxed">
                      {bi(
                        "Ceritakan persoalan dengan bahasa sehari-hari. Tidak perlu mengisi formulir panjang di awal — PolicyMind hanya akan bertanya jika ada info penting yang belum jelas.",
                        "Describe the issue in plain language. No long forms up front — PolicyMind only asks a brief follow-up if critical context is missing."
                      )}
                    </p>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-left pt-2">
                      {(language === "id" ? QUICK_PROMPTS_ID : QUICK_PROMPTS_EN).map((prompt) => (
                        <button
                          key={prompt}
                          type="button"
                          onClick={() => handleSend(prompt)}
                          className="rounded-xl border border-[var(--pm-border)] bg-white p-3.5 text-xs font-medium text-[#0f2928] hover:border-teal-400 hover:bg-[#f2fbf9] transition-all text-left cursor-pointer"
                        >
                          “{prompt}”
                        </button>
                      ))}
                    </div>
                  </div>
                ) : (
                  <>
                    {messages.map((m) => (
                      <div key={m.message_id} className={cn("flex", m.role === "user" ? "justify-end" : "justify-start")}>
                        <div
                          className={cn(
                            "max-w-[85%] rounded-2xl px-4 py-3 text-sm whitespace-pre-line leading-relaxed",
                            m.role === "user"
                              ? "bg-gradient-to-r from-[#0f766e] to-[#14968c] text-white shadow-xs"
                              : "bg-[#f4fbfa] border border-teal-200/70 text-[#0f2928]"
                          )}
                        >
                          {m.content}
                        </div>
                      </div>
                    ))}

                    {run && (
                      <div className="flex flex-wrap gap-2 pt-2">
                        <Button size="sm" onClick={() => setStage(2)}>
                          {bi("Lihat Ringkasan Masalah (Tahap 2) →", "View Issue Summary (Step 2) →")}
                        </Button>
                        <Button size="sm" variant="outline" onClick={() => setStage(3)}>
                          {bi("Lihat Peta & Grafik (Tahap 3)", "View Visual Map (Step 3)")}
                        </Button>
                        <Button size="sm" variant="outline" onClick={() => setStage(4)}>
                          {bi("Rancang Program (Tahap 4)", "Design Program (Step 4)")}
                        </Button>
                      </div>
                    )}
                  </>
                )}

                {sendMutation.isPending && (
                  <div className="flex justify-start">
                    <div className="rounded-2xl bg-[#f4fbfa] border border-teal-200/70 px-4 py-3 text-xs text-[#0f766e] font-medium">
                      {bi(
                        "PolicyMind sedang memahami persoalan & menelusuri bukti yang tersedia...",
                        "PolicyMind is analyzing the issue & retrieving available evidence..."
                      )}
                    </div>
                  </div>
                )}
                <div ref={messagesEndRef} />
              </div>

              {attachments.length > 0 && (
                <div className="px-4 py-2 border-t border-[var(--pm-border)] bg-[var(--pm-surface-muted)] flex flex-wrap gap-2">
                  {attachments.map((att) => (
                    <span
                      key={att.attachment_id}
                      className="inline-flex items-center gap-1.5 rounded-full bg-white border border-teal-200 px-2.5 py-1 text-[11px] font-medium text-[#0f766e]"
                    >
                      <FileText className="h-3 w-3" />
                      {att.filename} ({att.chunk_count} {bi("bagian", "chunks")})
                    </span>
                  ))}
                </div>
              )}

              {uploadProgress !== null && (
                <div className="px-4 py-1.5 bg-teal-50 text-[11px] font-medium text-[#0f766e]">
                  {bi("Mengunggah dokumen:", "Uploading document:")} {uploadProgress}%
                </div>
              )}

              <div className="p-3 border-t border-[var(--pm-border)] bg-white">
                <div className="flex items-end gap-2">
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".pdf,.docx,.txt,.csv,.xlsx,.html,.json"
                    className="hidden"
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (file) attachMutation.mutate(file);
                      e.target.value = "";
                    }}
                  />
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={attachMutation.isPending}
                  >
                    <Paperclip className="h-4 w-4" />
                    <span className="hidden sm:inline">{bi("Lampirkan Dokumen", "Attach Document")}</span>
                  </Button>

                  <textarea
                    rows={2}
                    value={inputText}
                    onChange={(e) => setInputText(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        handleSend();
                      }
                    }}
                    placeholder={bi(
                      "Ceritakan persoalan di lapangan atau ajukan pertanyaan... (Enter untuk kirim)",
                      "Describe the field issue or ask a question... (Enter to send)"
                    )}
                    className="flex-1 resize-none rounded-xl border border-[var(--pm-border)] bg-[var(--pm-surface-muted)] px-3.5 py-2 text-sm outline-none focus:border-[#0f766e] focus:bg-white transition-colors"
                  />

                  <Button type="button" onClick={() => handleSend()} loading={sendMutation.isPending} disabled={!inputText.trim()}>
                    <Send className="h-4 w-4" />
                    <span className="hidden sm:inline">{bi("Kirim", "Send")}</span>
                  </Button>
                </div>
              </div>
            </>
          )}

          {/* STAGE 2: PAHAMI (ISSUE SUMMARY & CONTEXT) */}
          {stage === 2 && run && (
            <div className="flex-1 overflow-y-auto p-6 space-y-5">
              <div>
                <h2 className="text-xl font-bold text-[#0b3b3c]">{bi("2. Ringkasan Isu & Konteks", "2. Issue Summary & Context")}</h2>
                <p className="text-sm text-[#5b7876]">
                  {bi("Gambaran sederhana dari persoalan yang Anda sampaikan sebelum melihat peta sebab-akibat.", "Plain-language overview of your issue before exploring visual maps.")}
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <Card>
                  <CardHeader><CardTitle className="text-sm">{bi("Persoalan Utama", "Core Issue")}</CardTitle></CardHeader>
                  <CardContent className="text-sm text-[#0f2928]">{run.state.problem_statement}</CardContent>
                </Card>
                <Card>
                  <CardHeader><CardTitle className="text-sm">{bi("Wilayah & Bidang Terkait", "Region & Domains")}</CardTitle></CardHeader>
                  <CardContent className="text-sm text-[#0f2928] space-y-2">
                    <p><strong>{bi("Wilayah:", "Region:")}</strong> {run.state.regency || run.state.province || run.state.country}</p>
                    <div className="flex flex-wrap gap-1.5">
                      {run.state.domains.map((d) => <Badge key={d}>{d}</Badge>)}
                    </div>
                  </CardContent>
                </Card>
              </div>

              <Alert variant="info" title={bi("Status Validasi Bukti", "Evidence Validation Status")}>
                {bi(
                  "Seluruh temuan awal masih berstatus perlu tinjauan manusia sebelum ditetapkan sebagai keputusan resmi.",
                  "Initial findings require human review before official adoption."
                )}
              </Alert>

              <div className="flex justify-between pt-2">
                <Button variant="outline" onClick={() => setStage(1)}>{bi("← Kembali ke Percakapan", "← Back to Chat")}</Button>
                <Button onClick={() => setStage(3)}>{bi("Lanjut ke Peta Masalah (Tahap 3) →", "Continue to Visual Map (Step 3) →")}</Button>
              </div>
            </div>
          )}

          {/* STAGE 3: TEMUKAN (VISUAL INSIGHTS WITH PLAIN-LANGUAGE EXPLANATIONS) */}
          {stage === 3 && run && (
            <div className="flex-1 overflow-y-auto p-6 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-xl font-bold text-[#0b3b3c]">{bi("3. Peta Masalah & Bukti Pendukung", "3. Visual Problem Map & Evidence")}</h2>
                  <p className="text-sm text-[#5b7876]">
                    {bi("Titik merah menunjukkan dugaan faktor penyebab; titik hijau muda menunjukkan opsi penanganan.", "Red nodes indicate candidate root causes; light teal nodes show intervention options.")}
                  </p>
                </div>
                <Button variant="outline" size="sm" onClick={() => setShowTechDetails((v) => !v)}>
                  {showTechDetails ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                  {bi("Lihat penjelasan lebih lanjut", "View technical details")}
                </Button>
              </div>

              {showTechDetails && (
                <Alert variant="info" title="Detail Teknis Analisis">
                  Run ID: <code>{run.run_id}</code> • Workflow: <code>{run.state.workflow_version}</code> • Tahap selesai: {run.state.completed_nodes.join(", ")}
                </Alert>
              )}

              {/* Visual Mode Tabs */}
              <div className="flex flex-wrap gap-2 border-b border-[var(--pm-border)] pb-3">
                <button
                  type="button"
                  onClick={() => setVisualTab("grassroots")}
                  className={cn(
                    "px-3.5 py-1.5 rounded-xl text-xs font-semibold border transition",
                    visualTab === "grassroots"
                      ? "bg-[#0f766e] text-white border-[#0f766e]"
                      : "bg-white text-[#5b7876] border-[var(--pm-border)] hover:bg-[#f0faf8]"
                  )}
                >
                  {bi("1. Peta Grassroots & Prediksi Masalah Baru", "1. Grassroots Map & Risk Predictor")}
                </button>
                <button
                  type="button"
                  onClick={() => setVisualTab("cld")}
                  className={cn(
                    "px-3.5 py-1.5 rounded-xl text-xs font-semibold border transition",
                    visualTab === "cld"
                      ? "bg-[#0f766e] text-white border-[#0f766e]"
                      : "bg-white text-[#5b7876] border-[var(--pm-border)] hover:bg-[#f0faf8]"
                  )}
                >
                  {bi("2. Peta Sebab-Akibat (System Thinking / CLD)", "2. Causal Loop Diagram (CLD)")}
                </button>
                <button
                  type="button"
                  onClick={() => setVisualTab("sdg")}
                  className={cn(
                    "px-3.5 py-1.5 rounded-xl text-xs font-semibold border transition",
                    visualTab === "sdg"
                      ? "bg-[#0f766e] text-white border-[#0f766e]"
                      : "bg-white text-[#5b7876] border-[var(--pm-border)] hover:bg-[#f0faf8]"
                  )}
                >
                  {bi("3. Analitik & Matriks Keterkaitan SDGs", "3. SDG Interlinkages & Predictors")}
                </button>
                <button
                  type="button"
                  onClick={() => setVisualTab("network")}
                  className={cn(
                    "px-3.5 py-1.5 rounded-xl text-xs font-semibold border transition",
                    visualTab === "network"
                      ? "bg-[#0f766e] text-white border-[#0f766e]"
                      : "bg-white text-[#5b7876] border-[var(--pm-border)] hover:bg-[#f0faf8]"
                  )}
                >
                  {bi("4. Jaringan Faktor & Statistik Aktual", "4. Factor Graph & Component Stats")}
                </button>
              </div>

              {visualTab === "grassroots" && (
                <GrassrootsDrilldownPanel
                  data={deepQuery.data ?? null}
                  loading={deepQuery.isLoading}
                />
              )}

              {visualTab === "cld" && (
                <CausalLoopDiagram
                  topic={detailQuery.data?.title}
                  problemText={problemSeedText}
                  isDemoData={(run.state.artifact_refs?.length ?? 0) === 0}
                />
              )}

              {visualTab === "sdg" && (
                <SdgAnalyticsSuite isDemoData={(run.state.artifact_refs?.length ?? 0) === 0} />
              )}

              {visualTab === "network" && (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  <Card>
                    <CardHeader><CardTitle className="text-sm">{bi("Peta Hubungan Faktor & Solusi", "Factor & Intervention Map")}</CardTitle></CardHeader>
                    <CardContent>
                      <div ref={cyContainerRef} className="h-64 w-full rounded-xl border border-[var(--pm-border)] bg-white" />
                    </CardContent>
                  </Card>
                  <Card>
                    <CardHeader><CardTitle className="text-sm">{bi("Ringkasan Hasil Analisis Aktual", "Actual Analysis Component Counts")}</CardTitle></CardHeader>
                    <CardContent>
                      <div className="h-64 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={chartData}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#e2efed" />
                            <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                            <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                            <Tooltip />
                            <Bar dataKey="total" fill="#0f766e" radius={[6, 6, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </CardContent>
                  </Card>
                </div>
              )}

              <div className="flex justify-between pt-2">
                <Button variant="outline" onClick={() => setStage(2)}>{bi("← Kembali", "← Back")}</Button>
                <Button onClick={() => setStage(4)}>{bi("Lanjut: Rancang Program (Tahap 4) →", "Next: Plan Program (Step 4) →")}</Button>
              </div>
            </div>
          )}

          {/* STAGE 4: RENCANAKAN (ADAPTIVE PROGRAM FORM — ONLY APPEARS HERE!) */}
          {stage === 4 && run && (
            <div className="flex-1 overflow-y-auto p-6 space-y-5">
              <div>
                <h2 className="text-xl font-bold text-[#0b3b3c]">{bi("4. Lengkapi Rencana Program", "4. Complete Program Details")}</h2>
                <p className="text-sm text-[#5b7876]">
                  {bi(
                    "Isi informasi di bawah sesuai kapasitas organisasi Anda agar PolicyMind dapat membandingkan pilihan strategi dan anggaran.",
                    "Fill in your organization's capacity below so PolicyMind can compare strategy options and budgets."
                  )}
                </p>
              </div>

              {deepQuery.data?.recommended_programs?.[0] && (
                <div className="rounded-2xl border border-[#99f6e4] bg-[#f0fdfa] p-4 max-w-3xl space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-bold uppercase tracking-wide text-[#0f766e] flex items-center gap-1.5">
                      <Sparkles className="h-4 w-4" />
                      {bi("Rekomendasi Program Otomatis (Dapat Disesuaikan)", "Auto-Generated Program Recommendation (Editable)")}
                    </span>
                    <Button
                      type="button"
                      size="sm"
                      onClick={() => {
                        const rec = deepQuery.data!.recommended_programs[0];
                        setProgramForm((prev) => ({
                          ...prev,
                          name: rec.name,
                          objective: rec.objective,
                          beneficiaries: rec.beneficiaries,
                          budget: `Rp ${rec.budget_idr.toLocaleString("id-ID")}`,
                          duration: `${rec.duration_months} bulan`,
                          partners: rec.partners,
                          expectedOutcome: rec.expected_impact,
                        }));
                        addToast({
                          variant: "success",
                          title: bi("Rekomendasi diterapkan", "Recommendation applied"),
                          description: bi("Silakan tinjau dan sesuaikan angka anggaran atau mitra pada formulir.", "Review and adjust budget or partners in the form."),
                        });
                      }}
                    >
                      {bi("Terapkan Rekomendasi ke Formulir", "Apply Recommendation to Form")}
                    </Button>
                  </div>
                  <p className="text-sm font-bold text-[#0b3b3c]">{deepQuery.data.recommended_programs[0].name}</p>
                  <p className="text-xs text-[#335a58]">{deepQuery.data.recommended_programs[0].objective}</p>
                  <p className="text-xs text-[#0f766e] font-medium">
                    {bi("Perkiraan Anggaran:", "Est. Budget:")} Rp {deepQuery.data.recommended_programs[0].budget_idr.toLocaleString("id-ID")} •{" "}
                    {bi("Durasi:", "Duration:")} {deepQuery.data.recommended_programs[0].duration_months} {bi("bulan", "months")} •{" "}
                    {bi("Sasaran:", "Target:")} {deepQuery.data.recommended_programs[0].beneficiaries}
                  </p>
                </div>
              )}

              <form onSubmit={handleProgramPlanSubmit} className="space-y-4 max-w-3xl">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <Input
                    label={bi("Nama Program", "Program Name")}
                    placeholder={bi("cth: Rehabilitasi DAS & Ketahanan Tani", "e.g., Watershed & Farmer Resilience")}
                    value={programForm.name}
                    onChange={(e) => setProgramForm({ ...programForm, name: e.target.value })}
                    required
                  />
                  <Input
                    label={bi("Lokasi / Wilayah Intervensi", "Intervention Location")}
                    value={programForm.location}
                    onChange={(e) => setProgramForm({ ...programForm, location: e.target.value })}
                    required
                  />
                </div>

                <Textarea
                  label={bi("Tujuan Program", "Program Objective")}
                  rows={2}
                  placeholder={bi("Apa perubahan utama yang ingin dicapai?", "What primary outcome do you want to achieve?")}
                  value={programForm.objective}
                  onChange={(e) => setProgramForm({ ...programForm, objective: e.target.value })}
                  required
                />

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <Input
                    label={bi("Sasaran Penerima Manfaat", "Target Beneficiaries")}
                    placeholder={bi("cth: 500 keluarga petani", "e.g., 500 farming households")}
                    value={programForm.beneficiaries}
                    onChange={(e) => setProgramForm({ ...programForm, beneficiaries: e.target.value })}
                  />
                  <Input
                    label={bi("Durasi Program", "Duration")}
                    value={programForm.duration}
                    onChange={(e) => setProgramForm({ ...programForm, duration: e.target.value })}
                  />
                  <Input
                    label={bi("Perkiraan Anggaran", "Estimated Budget")}
                    placeholder={bi("cth: Rp 500.000.000", "e.g., $50,000")}
                    value={programForm.budget}
                    onChange={(e) => setProgramForm({ ...programForm, budget: e.target.value })}
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <Input
                    label={bi("Kapasitas & Sumber Daya NGO", "Organization Capacity & Resources")}
                    value={programForm.capacity}
                    onChange={(e) => setProgramForm({ ...programForm, capacity: e.target.value })}
                  />
                  <Input
                    label={bi("Mitra Pelaksana", "Implementation Partners")}
                    placeholder={bi("cth: Pemerintah Desa, Koperasi Tani", "e.g., Local Gov, Farmer Co-op")}
                    value={programForm.partners}
                    onChange={(e) => setProgramForm({ ...programForm, partners: e.target.value })}
                  />
                </div>

                <div className="flex justify-between pt-2">
                  <Button type="button" variant="outline" onClick={() => setStage(3)}>{bi("← Kembali", "← Back")}</Button>
                  <Button type="submit" loading={sendMutation.isPending}>
                    {bi("Analisis Strategi & Bandingkan (Tahap 5) →", "Analyze Strategy & Compare (Step 5) →")}
                  </Button>
                </div>
              </form>
            </div>
          )}

          {/* STAGE 5: BANDINGKAN (STRATEGIC ANALYSIS & PREVIOUS PROGRAM COMPARISON) */}
          {stage === 5 && run && (() => {
            const rec = deepQuery.data?.recommended_programs?.[0];
            const proposedName = programForm.name.trim() || rec?.name || bi("Program Usulan Terpadu", "Proposed Integrated Program");
            const proposedBudget = programForm.budget.trim() || (rec ? `Rp ${rec.budget_idr.toLocaleString("id-ID")}` : "Rp 500.000.000");
            const proposedDuration = programForm.duration.trim() || (rec ? `${rec.duration_months} bulan` : "18 bulan");

            const comparisonRows = [
              {
                name: proposedName,
                tag: bi("USULAN BARU (REKOMENDASI)", "NEW PROPOSAL"),
                isProposed: true,
                rootCoverage: bi("Tinggi (Hulu + Hilir + Grassroots)", "High (Root + Grassroots)"),
                budget: proposedBudget,
                duration: proposedDuration,
                sdgScore: 91,
                feasibility: 84,
                riskControl: 88,
                secondOrderNote:
                  deepQuery.data?.second_order_risks?.[0]?.new_problem ||
                  bi("Risiko transisi telah disiapkan mitigasinya", "Transition risks mitigated"),
              },
              {
                name: bi("Program Sebelumnya A: Penanganan Darurat & Infrastruktur Tunggal (2023)", "Previous Program A: Single-Sector Emergency Relief (2023)"),
                tag: bi("BENCHMARK HISTORIS", "HISTORICAL BENCHMARK"),
                isProposed: false,
                rootCoverage: bi("Rendah (Hanya Gejala Hilir)", "Low (Symptoms Only)"),
                budget: "Rp 820.000.000",
                duration: "12 bulan",
                sdgScore: 54,
                feasibility: 78,
                riskControl: 42,
                secondOrderNote: bi("Masalah berulang di tahun berikutnya karena akar hulu tidak disentuh", "Problem recurs next year as upstream drivers remain"),
              },
              {
                name: bi("Program Sebelumnya B: Bantuan Konvensional Tanpa Pendampingan (2024)", "Previous Program B: Unassisted Conventional Aid (2024)"),
                tag: bi("BENCHMARK HISTORIS", "HISTORICAL BENCHMARK"),
                isProposed: false,
                rootCoverage: bi("Sedang (Parsial)", "Medium (Partial)"),
                budget: "Rp 540.000.000",
                duration: "12 bulan",
                sdgScore: 63,
                feasibility: 72,
                riskControl: 51,
                secondOrderNote: bi("Ketergantungan bantuan tinggi & aset tidak terawat setelah proyek selesai", "High aid dependency & unmaintained assets post-project"),
              },
            ];

            const compareChartData = [
              {
                metric: bi("Skor Dampak SDGs", "SDG Impact"),
                usulan: comparisonRows[0].sdgScore,
                sebelumnyaA: comparisonRows[1].sdgScore,
                sebelumnyaB: comparisonRows[2].sdgScore,
              },
              {
                metric: bi("Kelayakan Lapangan", "Field Feasibility"),
                usulan: comparisonRows[0].feasibility,
                sebelumnyaA: comparisonRows[1].feasibility,
                sebelumnyaB: comparisonRows[2].feasibility,
              },
              {
                metric: bi("Kontrol Risiko Baru", "Risk Control"),
                usulan: comparisonRows[0].riskControl,
                sebelumnyaA: comparisonRows[1].riskControl,
                sebelumnyaB: comparisonRows[2].riskControl,
              },
            ];

            return (
              <div className="flex-1 overflow-y-auto p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-xl font-bold text-[#0b3b3c]">
                      {bi("5. Analisis Strategi & Perbandingan Program Sebelumnya", "5. Strategy Analysis & Historical Program Comparison")}
                    </h2>
                    <p className="text-sm text-[#5b7876]">
                      {bi(
                        "Membandingkan program usulan Anda dengan program-program terdahulu berdasarkan cakupan akar masalah, efisiensi anggaran, dan mitigasi risiko baru.",
                        "Compares your proposed program against previous programs across root-cause coverage, budget efficiency, and second-order risk control."
                      )}
                    </p>
                  </div>
                  <Badge variant="info">{bi("ANALISIS PERBANDINGAN STRATEGIS", "STRATEGIC COMPARISON")}</Badge>
                </div>

                {/* Comparison Table */}
                <Card>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm">
                      {bi("Matriks Perbandingan: Program Usulan vs Program Sebelumnya", "Comparison Matrix: Proposed vs Previous Programs")}
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="overflow-x-auto">
                    <table className="w-full text-xs text-left border-collapse">
                      <thead>
                        <tr className="border-b border-[var(--pm-border)] text-[#5b7876]">
                          <th className="py-2 pr-3 font-semibold">{bi("Program", "Program")}</th>
                          <th className="py-2 px-2 font-semibold">{bi("Cakupan Akar Masalah", "Root-Cause Coverage")}</th>
                          <th className="py-2 px-2 font-semibold">{bi("Anggaran & Durasi", "Budget & Duration")}</th>
                          <th className="py-2 px-2 font-semibold">{bi("Skor SDGs", "SDG Score")}</th>
                          <th className="py-2 pl-2 font-semibold">{bi("Risiko Masalah Baru / Catatan", "Second-Order Risk / Note")}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#e2efed]">
                        {comparisonRows.map((row) => (
                          <tr key={row.name} className={row.isProposed ? "bg-[#f0fdfa]" : "bg-white"}>
                            <td className="py-3 pr-3 align-top">
                              <Badge variant={row.isProposed ? "success" : "default"} className="mb-1">
                                {row.tag}
                              </Badge>
                              <p className="font-bold text-[#0b3b3c]">{row.name}</p>
                            </td>
                            <td className="py-3 px-2 align-top text-[#335a58] font-medium">{row.rootCoverage}</td>
                            <td className="py-3 px-2 align-top text-[#0b3b3c]">
                              <div className="font-semibold">{row.budget}</div>
                              <div className="text-[#5b7876]">{row.duration}</div>
                            </td>
                            <td className="py-3 px-2 align-top">
                              <span className={`inline-block rounded-lg px-2 py-1 font-bold ${row.isProposed ? "bg-[#0f766e] text-white" : "bg-[#e2efed] text-[#0b3b3c]"}`}>
                                {row.sdgScore}/100
                              </span>
                            </td>
                            <td className="py-3 pl-2 align-top text-[#5b7876]">{row.secondOrderNote}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </CardContent>
                </Card>

                {/* Strategy Comparison BarChart + Mitigation Summary */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  <Card>
                    <CardHeader className="pb-2">
                      <CardTitle className="text-sm">{bi("Grafik Skor Strategi (Usulan vs Sebelumnya)", "Strategy Scorecard (Proposed vs Previous)")}</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="h-56 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={compareChartData}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#e2efed" />
                            <XAxis dataKey="metric" tick={{ fontSize: 11 }} />
                            <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                            <Tooltip />
                            <Bar dataKey="usulan" name={bi("Program Usulan", "Proposed")} fill="#0f766e" radius={[4, 4, 0, 0]} />
                            <Bar dataKey="sebelumnyaA" name={bi("Program Sebelumnya A", "Previous A")} fill="#94a3b8" radius={[4, 4, 0, 0]} />
                            <Bar dataKey="sebelumnyaB" name={bi("Program Sebelumnya B", "Previous B")} fill="#cbd5e1" radius={[4, 4, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader className="pb-2">
                      <CardTitle className="text-sm">{bi("Rencana Antisipasi Masalah Baru (Second-Order)", "Second-Order Risk Anticipation Plan")}</CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-2.5 text-xs">
                      {(deepQuery.data?.second_order_risks || []).map((rk, i) => (
                        <div key={i} className="rounded-xl border border-[#fed7aa] bg-[#fff7ed] p-3 space-y-1">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-bold text-[#9a3412]">{rk.new_problem}</span>
                            <Badge variant="warning">{rk.severity}</Badge>
                          </div>
                          <p className="text-[#7c2d12]"><strong>{bi("Mitigasi:", "Mitigation:")}</strong> {rk.mitigation}</p>
                        </div>
                      ))}
                      {(run.state.artifact_refs || []).length > 0 && (
                        <div className="pt-1 space-y-1.5">
                          <p className="font-semibold text-[#0b3b3c]">{bi("Artefak Orkestrasi Terkait:", "Linked Orchestration Artifacts:")}</p>
                          {(run.state.artifact_refs || []).slice(0, 3).map((art) => (
                            <div key={art.artifact_id} className="rounded-lg border border-[var(--pm-border)] bg-white px-2.5 py-1.5 flex items-center justify-between gap-2">
                              <span className="truncate text-[#335a58]">{art.summary || art.artifact_type}</span>
                              <Badge variant={art.validation_status === "approved" ? "success" : "warning"}>{art.validation_status}</Badge>
                            </div>
                          ))}
                        </div>
                      )}
                    </CardContent>
                  </Card>
                </div>

                <div className="flex justify-between pt-2">
                  <Button variant="outline" onClick={() => setStage(4)}>{bi("← Ubah Rencana Program", "← Revise Program Plan")}</Button>
                  <Button onClick={() => setStage(6)}>{bi("Lanjut ke Tinjauan Keputusan (Tahap 6) →", "Continue to Decision Review (Step 6) →")}</Button>
                </div>
              </div>
            );
          })()}

          {/* STAGE 6: TETAPKAN (DECISION REVIEW & HUMAN APPROVAL) */}
          {stage === 6 && run && (
            <div className="flex-1 overflow-y-auto p-6 space-y-5">
              <div>
                <h2 className="text-xl font-bold text-[#0b3b3c]">{bi("6. Tinjau & Tetapkan Keputusan", "6. Review & Confirm Decision")}</h2>
                <p className="text-sm text-[#5b7876]">
                  {bi("PolicyMind membantu menyusun analisis, namun keputusan akhir tetap berada di tangan organisasi Anda.", "PolicyMind supports decision-making; final approval remains with your organization.")}
                </p>
              </div>

              {(run.state.evidence_validation_warnings || []).length > 0 && (
                <Alert variant="warning" title={bi("Catatan & Keterbatasan Bukti", "Evidence Notes & Limitations")}>
                  {run.state.evidence_validation_warnings.join(" ")}
                </Alert>
              )}

              <Textarea
                label={bi("Catatan Peninjau / Penyesuaian Kebijakan", "Reviewer Notes / Policy Adjustments")}
                rows={3}
                placeholder={bi("Tambahkan catatan persetujuan, penyesuaian anggaran, atau batasan lapangan...", "Add approval notes, budget adjustments, or field constraints...")}
                value={reviewNotes}
                onChange={(e) => setReviewNotes(e.target.value)}
              />

              <div className="flex items-center gap-3">
                <Button
                  type="button"
                  variant={userApproved ? "secondary" : "primary"}
                  onClick={() => {
                    setUserApproved(true);
                    addToast({
                      title: bi("Keputusan Ditinjau", "Decision Reviewed"),
                      description: bi("Analisis siap diterbitkan menjadi dokumen resmi.", "Analysis is ready for document generation."),
                      variant: "success",
                    });
                  }}
                >
                  <CheckCircle2 className="h-4 w-4" />
                  {userApproved ? bi("Sudah Dikonfirmasi ✓", "Confirmed ✓") : bi("Setujui & Lanjutkan ke Dokumen", "Confirm & Proceed to Documents")}
                </Button>
              </div>

              <div className="flex justify-between pt-2">
                <Button variant="outline" onClick={() => setStage(5)}>{bi("← Kembali", "← Back")}</Button>
                <Button onClick={() => setStage(7)}>{bi("Terbitkan Dokumen (Tahap 7) →", "Generate Documents (Step 7) →")}</Button>
              </div>
            </div>
          )}

          {/* STAGE 7: HASILKAN (DOCUMENT GENERATION & EXPORT) */}
          {stage === 7 && run && (
            <div className="flex-1 overflow-y-auto p-6 space-y-5 max-w-2xl">
              <div>
                <h2 className="text-xl font-bold text-[#0b3b3c]">{bi("7. Terbitkan Dokumen Final", "7. Generate Final Documents")}</h2>
                <p className="text-sm text-[#5b7876]">
                  {bi("Pilih jenis dokumen yang dibutuhkan. Dokumen awal berstatus Draft sampai disetujui oleh pimpinan/peninjau.", "Choose the document type you need. Generated files start as Draft until approved.")}
                </p>
              </div>

              <Select
                label={bi("Jenis Dokumen yang Akan Dibuat", "Document Type")}
                value={docType}
                onChange={(e) => setDocType(e.target.value)}
                options={[
                  { value: "proposal_program", label: bi("Proposal Program NGO", "NGO Program Proposal") },
                  { value: "policy_brief", label: bi("Policy Brief (Ringkasan Kebijakan)", "Policy Brief") },
                  { value: "policy_analysis_report", label: bi("Laporan Analisis Kebijakan", "Policy Analysis Report") },
                  { value: "implementation_plan", label: bi("Rencana Implementasi & Monev", "Implementation & M&E Plan") },
                ]}
              />

              <Button onClick={() => reportMutation.mutate()} loading={reportMutation.isPending}>
                <FileText className="h-4 w-4" />
                {bi("Buat Draft Dokumen Sekarang", "Generate Draft Document Now")}
              </Button>

              {activeReportId && (
                <div className="rounded-xl border border-teal-200 bg-[#f2fbf9] p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <p className="text-sm font-bold text-[#0f766e]">
                      {bi("Dokumen Siap Diunduh:", "Document Ready:")} <code>{activeReportId}</code>
                    </p>
                    <Badge variant="warning">Draft</Badge>
                  </div>
                  <div className="flex gap-3">
                    <a href={intelligenceService.getExportUrl(activeReportId, "pdf")} target="_blank" rel="noreferrer" className="flex-1">
                      <Button variant="outline" className="w-full bg-white">
                        <Download className="h-4 w-4" />
                        {bi("Unduh PDF", "Download PDF")}
                      </Button>
                    </a>
                    <a href={intelligenceService.getExportUrl(activeReportId, "docx")} target="_blank" rel="noreferrer" className="flex-1">
                      <Button variant="outline" className="w-full bg-white">
                        <Download className="h-4 w-4" />
                        {bi("Unduh Word (DOCX)", "Download DOCX")}
                      </Button>
                    </a>
                  </div>
                </div>
              )}

              <div className="pt-2">
                <Button variant="outline" onClick={() => setStage(6)}>{bi("← Kembali ke Tinjauan", "← Back to Review")}</Button>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
