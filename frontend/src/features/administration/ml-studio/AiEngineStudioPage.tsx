import { useEffect, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  Activity,
  CheckCircle2,
  Copy,
  Cpu,
  Database,
  Download,
  FileSpreadsheet,
  RefreshCw,
  Save,
  Server,
  Sliders,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Button } from "@/components/ui/button";
import { Alert, Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { apiClient } from "@/lib/api-client";
import { useTranslation } from "@/lib/i18n";
import { useUiStore } from "@/stores/ui-store";

interface MlStudioData {
  generated_at: string;
  scraped_model: {
    raw_records: number;
    cleaned_unique_records: number;
    duplicates_or_noise_removed: number;
    splits: { train: number; validation: number; test: number };
    classes: string[];
    vocabulary_size: number;
    metrics_test_split: {
      macro_f1: number;
      micro_f1: number;
      weighted_f1: number;
      subset_accuracy: number;
    };
    confusion_matrix?: {
      labels: string[];
      matrix: number[][];
    };
    per_class: Record<string, { precision: number; recall: number; f1: number; support: number }>;
    governance_note?: string;
  } | null;
  baseline_model: {
    model_version: string;
    dataset_version: string;
    macro_f1: number;
    micro_f1: number;
    weighted_f1: number;
    hamming_loss: number;
    inference_latency_ms_avg: number;
    split_info?: { train: number; validation: number; test: number };
  } | null;
  datasets: Array<{
    name: string;
    path: string;
    exists: boolean;
    records: number;
    size_kb: number;
    origin: string;
  }>;
  sample_documents: string[];
  db_stats: {
    documents: number;
    chunks: number;
    conversations: number;
    workflow_runs: number;
    reports: number;
  };
  engines: Array<{
    name: string;
    status: "online" | "fallback_active" | "offline";
    detail: string;
    role: string;
  }>;
  runtime_config: {
    confidence_threshold: number;
    rag_top_k: number;
    chunk_size_tokens: number;
    chunk_overlap_pct: number;
    ollama_model: string;
    embedding_model: string;
    offline_fallback_enabled: boolean;
    human_review_required: boolean;
    updated_at: string | null;
  };
}

const DOMAIN_SHORT: Record<string, string> = {
  climate: "Iklim",
  economy: "Ekonomi",
  education: "Pendidikan",
  environment: "Lingkungan",
  food_security: "Pangan",
  governance: "Tata Kelola",
  health: "Kesehatan",
  social_development: "Sosial",
};

export function AiEngineStudioPage() {
  const { bi } = useTranslation();
  const addToast = useUiStore((s) => s.addToast);
  const [activeTab, setActiveTab] = useState<"training" | "datasets" | "config" | "export">("training");

  const studioQuery = useQuery({
    queryKey: ["admin-ml-studio"],
    queryFn: async ({ signal }) => {
      const resp = await apiClient.get<MlStudioData>("/monitoring/ml-studio", { signal });
      return resp.data;
    },
  });

  const [cfgForm, setCfgForm] = useState({
    confidence_threshold: 0.45,
    rag_top_k: 5,
    chunk_size_tokens: 500,
    chunk_overlap_pct: 12,
    ollama_model: "llama3.1:8b",
    embedding_model: "intfloat/multilingual-e5-small",
    offline_fallback_enabled: true,
    human_review_required: true,
  });

  useEffect(() => {
    if (studioQuery.data?.runtime_config) {
      const rc = studioQuery.data.runtime_config;
      setCfgForm({
        confidence_threshold: rc.confidence_threshold,
        rag_top_k: rc.rag_top_k,
        chunk_size_tokens: rc.chunk_size_tokens,
        chunk_overlap_pct: rc.chunk_overlap_pct,
        ollama_model: rc.ollama_model,
        embedding_model: rc.embedding_model,
        offline_fallback_enabled: rc.offline_fallback_enabled,
        human_review_required: rc.human_review_required,
      });
    }
  }, [studioQuery.data?.runtime_config]);

  const saveConfigMutation = useMutation({
    mutationFn: async () => {
      const resp = await apiClient.post("/monitoring/ml-studio/config", cfgForm);
      return resp.data;
    },
    onSuccess: () => {
      studioQuery.refetch();
      addToast({
        variant: "success",
        title: bi("Konfigurasi mesin AI tersimpan", "AI engine configuration saved"),
        description: bi("Parameter RAG, LLM, dan ambang batas prediksi berhasil diperbarui.", "RAG, LLM, and prediction thresholds updated."),
      });
    },
    onError: () => {
      addToast({
        variant: "error",
        title: bi("Gagal menyimpan konfigurasi", "Failed to save configuration"),
      });
    },
  });

  const data = studioQuery.data;
  const sm = data?.scraped_model;

  const perClassChartData = sm
    ? Object.entries(sm.per_class).map(([cls, m]) => ({
        domain: DOMAIN_SHORT[cls] || cls,
        Precision: +(m.precision * 100).toFixed(1),
        Recall: +(m.recall * 100).toFixed(1),
        F1: +(m.f1 * 100).toFixed(1),
        support: m.support,
      }))
    : [];

  const buildMarkdownReport = () => {
    if (!sm) return "";
    const lines = [
      "## Evaluasi Model Prediktor Multi-Domain POLICYMIND",
      `- Total Record Mentah: ${sm.raw_records}`,
      `- Record Unik Bersih: ${sm.cleaned_unique_records} (Dihapus: ${sm.duplicates_or_noise_removed})`,
      `- Pembagian Data: Train=${sm.splits.train}, Validation=${sm.splits.validation}, Test=${sm.splits.test}`,
      `- Ukuran Kosakata TF-IDF: ${sm.vocabulary_size}`,
      `- Macro F1: ${sm.metrics_test_split.macro_f1} | Micro F1: ${sm.metrics_test_split.micro_f1} | Weighted F1: ${sm.metrics_test_split.weighted_f1} | Subset Accuracy: ${sm.metrics_test_split.subset_accuracy}`,
      "",
      "| Domain | Precision | Recall | F1-Score | Support |",
      "| :--- | :---: | :---: | :---: | :---: |",
      ...Object.entries(sm.per_class).map(
        ([cls, m]) => `| ${cls} | ${m.precision.toFixed(4)} | ${m.recall.toFixed(4)} | ${m.f1.toFixed(4)} | ${m.support} |`
      ),
    ];
    return lines.join("\n");
  };

  const handleCopyMarkdown = async () => {
    await navigator.clipboard.writeText(buildMarkdownReport());
    addToast({
      variant: "success",
      title: bi("Tabel laporan disalin", "Report table copied"),
      description: bi("Siap ditempel ke dokumen laporan atau publikasi IEEE.", "Ready to paste into reports or IEEE papers."),
    });
  };

  const handleDownloadJson = () => {
    if (!data) return;
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "policymind_ml_studio_metrics.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="inline-flex items-center gap-1.5 rounded-full bg-[#f0fdfa] border border-[#99f6e4] px-3 py-1 text-xs font-semibold text-[#0f766e] mb-2">
            <Cpu className="h-3.5 w-3.5" />
            {bi("KHUSUS ADMIN • BACKEND AI & ML ENGINE", "ADMIN ONLY • BACKEND AI & ML ENGINE")}
          </div>
          <h1 className="text-2xl font-bold text-[#0b3b3c]">
            {bi("Mesin AI, RAG, Deep Learning & Training Studio", "AI, RAG, Deep Learning & Training Studio")}
          </h1>
          <p className="text-sm text-[#5b7876]">
            {bi(
              "Pantau hasil pelatihan model, Confusion Matrix, dataset korpus, status mesin RAG/LLM, konfigurasi parameter, dan ekspor metrik untuk laporan.",
              "Monitor training results, Confusion Matrix, datasets, RAG/LLM engine health, runtime tuning, and export verified metrics for reporting."
            )}
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={() => studioQuery.refetch()} loading={studioQuery.isFetching}>
          <RefreshCw className="h-4 w-4" />
          {bi("Muat Ulang Data", "Refresh")}
        </Button>
      </div>

      {/* Navigation Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-[var(--pm-border)] pb-3">
        {[
          { id: "training", label: bi("1. Hasil Training & Confusion Matrix", "1. Training & Confusion Matrix"), icon: Activity },
          { id: "datasets", label: bi("2. Dataset & Korpus RAG", "2. Datasets & RAG Corpus"), icon: Database },
          { id: "config", label: bi("3. Pengaturan Mesin LLM & RAG", "3. LLM & RAG Configuration"), icon: Sliders },
          { id: "export", label: bi("4. Ekspor Hasil untuk Laporan", "4. Export for Reports / IEEE"), icon: FileSpreadsheet },
        ].map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold border transition ${
                active
                  ? "bg-[#0f766e] text-white border-[#0f766e]"
                  : "bg-white text-[#5b7876] border-[var(--pm-border)] hover:bg-[#f0faf8]"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {studioQuery.isLoading && (
        <Card>
          <CardContent className="p-8 text-sm text-[#5b7876]">
            {bi("Memuat metrik training, confusion matrix, dan status mesin AI...", "Loading training metrics, confusion matrix, and AI engine status...")}
          </CardContent>
        </Card>
      )}

      {/* TAB 1: TRAINING METRICS & 8x8 CONFUSION MATRIX */}
      {data && activeTab === "training" && sm && (
        <div className="space-y-5">
          {/* KPI Summary Row */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-[#5b7876]">{bi("Korpus Latih Bersih", "Cleaned Training Corpus")}</p>
                <p className="text-2xl font-extrabold text-[#0b3b3c] mt-1">{sm.cleaned_unique_records.toLocaleString("id-ID")}</p>
                <p className="text-[11px] text-[#0f766e] mt-0.5">
                  Train {sm.splits.train} • Val {sm.splits.validation} • Test {sm.splits.test}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-[#5b7876]">Macro F1-Score (Test Split)</p>
                <p className="text-2xl font-extrabold text-[#0f766e] mt-1">{(sm.metrics_test_split.macro_f1 * 100).toFixed(2)}%</p>
                <p className="text-[11px] text-[#5b7876] mt-0.5">Skor: {sm.metrics_test_split.macro_f1}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-[#5b7876]">Micro F1-Score (Test Split)</p>
                <p className="text-2xl font-extrabold text-[#0f766e] mt-1">{(sm.metrics_test_split.micro_f1 * 100).toFixed(2)}%</p>
                <p className="text-[11px] text-[#5b7876] mt-0.5">Weighted F1: {sm.metrics_test_split.weighted_f1}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4">
                <p className="text-xs text-[#5b7876]">{bi("Fitur Kosakata TF-IDF", "TF-IDF Vocabulary Features")}</p>
                <p className="text-2xl font-extrabold text-[#0b3b3c] mt-1">{sm.vocabulary_size.toLocaleString("id-ID")}</p>
                <p className="text-[11px] text-[#5b7876] mt-0.5">Subset Accuracy: {(sm.metrics_test_split.subset_accuracy * 100).toFixed(2)}%</p>
              </CardContent>
            </Card>
          </div>

          {/* 8x8 Confusion Matrix Heatmap */}
          {sm.confusion_matrix && (
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-base">
                  {bi("Confusion Matrix (8 Domain — 502 Data Uji Held-Out)", "Confusion Matrix (8 Domains — 502 Held-Out Test Records)")}
                </CardTitle>
                <CardDescription className="text-xs">
                  {bi(
                    "Baris = Label Aktual, Kolom = Prediksi Model. Diagonal hijau tua menunjukkan prediksi benar.",
                    "Rows = Actual Labels, Columns = Model Predictions. Dark green diagonal indicates correct predictions."
                  )}
                </CardDescription>
              </CardHeader>
              <CardContent className="overflow-x-auto">
                <table className="w-full border-collapse text-xs text-center">
                  <thead>
                    <tr>
                      <th className="p-2 text-left text-[#5b7876] font-semibold">Aktual \ Prediksi</th>
                      {sm.confusion_matrix.labels.map((lbl) => (
                        <th key={lbl} className="p-2 font-bold text-[#0b3b3c] whitespace-nowrap">
                          {DOMAIN_SHORT[lbl] || lbl}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {sm.confusion_matrix.labels.map((rowLbl, rIdx) => {
                      const rowVals = sm.confusion_matrix!.matrix[rIdx] || [];
                      const rowMax = Math.max(1, ...rowVals);
                      return (
                        <tr key={rowLbl}>
                          <td className="p-2 text-left font-bold text-[#0b3b3c] border-t border-[#e2efed] whitespace-nowrap">
                            {DOMAIN_SHORT[rowLbl] || rowLbl}
                          </td>
                          {rowVals.map((val, cIdx) => {
                            const isDiag = rIdx === cIdx;
                            const intensity = val / rowMax;
                            const bg = isDiag
                              ? val > 0
                                ? `rgba(15, 118, 110, ${0.25 + intensity * 0.75})`
                                : "#f1f5f9"
                              : val > 0
                                ? `rgba(239, 68, 68, ${0.15 + Math.min(0.65, intensity * 0.8)})`
                                : "#f8fafc";
                            const color = isDiag && intensity > 0.45 ? "#ffffff" : val > 0 && !isDiag ? "#991b1b" : "#334155";
                            return (
                              <td
                                key={`${rIdx}-${cIdx}`}
                                className="p-2 border border-white font-bold rounded-sm"
                                style={{ backgroundColor: bg, color }}
                                title={`Aktual: ${rowLbl} | Prediksi: ${sm.confusion_matrix!.labels[cIdx]} = ${val}`}
                              >
                                {val}
                              </td>
                            );
                          })}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </CardContent>
            </Card>
          )}

          {/* Per-Class Chart & Table */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">{bi("Grafik Precision, Recall & F1 per Domain (%)", "Per-Domain Precision, Recall & F1 (%)")}</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={perClassChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2efed" />
                      <XAxis dataKey="domain" tick={{ fontSize: 10 }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: "11px" }} />
                      <Bar dataKey="Precision" fill="#0b3b3c" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="Recall" fill="#0f766e" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="F1" fill="#14b8a6" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">{bi("Tabel Metrik Rinci per Domain", "Detailed Per-Domain Metrics")}</CardTitle>
              </CardHeader>
              <CardContent className="overflow-x-auto">
                <table className="w-full text-xs text-left border-collapse">
                  <thead>
                    <tr className="border-b border-[var(--pm-border)] text-[#5b7876]">
                      <th className="py-2 pr-2">Domain</th>
                      <th className="py-2 px-2 text-center">Precision</th>
                      <th className="py-2 px-2 text-center">Recall</th>
                      <th className="py-2 px-2 text-center">F1-Score</th>
                      <th className="py-2 pl-2 text-center">Support</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#e2efed]">
                    {Object.entries(sm.per_class).map(([cls, m]) => (
                      <tr key={cls}>
                        <td className="py-2 pr-2 font-bold text-[#0b3b3c]">{DOMAIN_SHORT[cls] || cls}</td>
                        <td className="py-2 px-2 text-center">{m.precision.toFixed(4)}</td>
                        <td className="py-2 px-2 text-center">{m.recall.toFixed(4)}</td>
                        <td className="py-2 px-2 text-center font-bold text-[#0f766e]">{m.f1.toFixed(4)}</td>
                        <td className="py-2 pl-2 text-center">{m.support}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </CardContent>
            </Card>
          </div>
        </div>
      )}

      {/* TAB 2: DATASETS & LIVE RAG CORPUS */}
      {data && activeTab === "datasets" && (
        <div className="space-y-5">
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
            {[
              { label: bi("Dokumen MySQL", "MySQL Documents"), val: data.db_stats.documents },
              { label: bi("Chunk Teks RAG", "RAG Text Chunks"), val: data.db_stats.chunks },
              { label: bi("Percakapan", "Conversations"), val: data.db_stats.conversations },
              { label: bi("Eksekusi Agen", "Agent Runs"), val: data.db_stats.workflow_runs },
              { label: bi("Laporan Tersimpan", "Saved Reports"), val: data.db_stats.reports },
            ].map((stat) => (
              <Card key={stat.label}>
                <CardContent className="p-3.5 text-center">
                  <p className="text-[11px] text-[#5b7876]">{stat.label}</p>
                  <p className="text-xl font-extrabold text-[#0b3b3c] mt-1">{stat.val}</p>
                </CardContent>
              </Card>
            ))}
          </div>

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">{bi("Inventaris Dataset Training & Korpus", "Training Dataset & Corpus Inventory")}</CardTitle>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-xs text-left border-collapse">
                <thead>
                  <tr className="border-b border-[var(--pm-border)] text-[#5b7876]">
                    <th className="py-2 pr-3">{bi("Nama Dataset", "Dataset Name")}</th>
                    <th className="py-2 px-2">{bi("Lokasi File", "File Path")}</th>
                    <th className="py-2 px-2 text-right">{bi("Jumlah Record", "Records")}</th>
                    <th className="py-2 px-2 text-right">{bi("Ukuran", "Size")}</th>
                    <th className="py-2 pl-2">{bi("Asal / Status", "Origin")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#e2efed]">
                  {data.datasets.map((ds) => (
                    <tr key={ds.path}>
                      <td className="py-2.5 pr-3 font-bold text-[#0b3b3c]">{ds.name}</td>
                      <td className="py-2.5 px-2 font-mono text-[11px] text-[#5b7876]">{ds.path}</td>
                      <td className="py-2.5 px-2 text-right font-bold text-[#0f766e]">{ds.records.toLocaleString("id-ID")}</td>
                      <td className="py-2.5 px-2 text-right">{ds.size_kb} KB</td>
                      <td className="py-2.5 pl-2">
                        <Badge variant={ds.exists ? "info" : "warning"}>{ds.origin}</Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </div>
      )}

      {/* TAB 3: LLM, RAG & DEEP LEARNING ENGINE CONFIG */}
      {data && activeTab === "config" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {/* Live Engine Status */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base flex items-center gap-2">
                <Server className="h-4 w-4 text-[#0f766e]" />
                {bi("Status Mesin Backend (LLM, RAG, Graf & Database)", "Backend Engine Health (LLM, RAG, Graph & DB)")}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {data.engines.map((eng) => (
                <div key={eng.name} className="rounded-xl border border-[var(--pm-border)] bg-[#f7fbfa] p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-[#0b3b3c]">{eng.name}</span>
                    <Badge variant={eng.status === "online" ? "success" : eng.status === "fallback_active" ? "info" : "warning"}>
                      {eng.status === "online"
                        ? "ONLINE"
                        : eng.status === "fallback_active"
                          ? "OFFLINE FALLBACK AKTIF"
                          : "OFFLINE"}
                    </Badge>
                  </div>
                  <p className="text-[#5b7876]">{eng.role}</p>
                  <p className="font-mono text-[11px] text-[#0f766e]">{eng.detail}</p>
                </div>
              ))}
            </CardContent>
          </Card>

          {/* Runtime Config Form */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base flex items-center gap-2">
                <Sliders className="h-4 w-4 text-[#0f766e]" />
                {bi("Pengaturan Parameter RAG, LLM & Klasifikasi", "RAG, LLM & Classification Runtime Settings")}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <Input
                  label={bi("Ambang Batas Keyakinan (0.1–0.95)", "Confidence Threshold (0.1–0.95)")}
                  type="number"
                  step="0.05"
                  value={cfgForm.confidence_threshold}
                  onChange={(e) => setCfgForm({ ...cfgForm, confidence_threshold: Number(e.target.value) })}
                />
                <Input
                  label={bi("Jumlah Top-K Retrieval RAG", "RAG Top-K Retrieval")}
                  type="number"
                  value={cfgForm.rag_top_k}
                  onChange={(e) => setCfgForm({ ...cfgForm, rag_top_k: Number(e.target.value) })}
                />
                <Input
                  label={bi("Ukuran Chunk (Token)", "Chunk Size (Tokens)")}
                  type="number"
                  value={cfgForm.chunk_size_tokens}
                  onChange={(e) => setCfgForm({ ...cfgForm, chunk_size_tokens: Number(e.target.value) })}
                />
                <Input
                  label={bi("Overlap Chunk (%)", "Chunk Overlap (%)")}
                  type="number"
                  value={cfgForm.chunk_overlap_pct}
                  onChange={(e) => setCfgForm({ ...cfgForm, chunk_overlap_pct: Number(e.target.value) })}
                />
              </div>

              <Input
                label={bi("Model LLM Lokal (Ollama)", "Local LLM Model (Ollama)")}
                value={cfgForm.ollama_model}
                onChange={(e) => setCfgForm({ ...cfgForm, ollama_model: e.target.value })}
              />
              <Input
                label={bi("Model Embedding Multibahasa", "Multilingual Embedding Model")}
                value={cfgForm.embedding_model}
                onChange={(e) => setCfgForm({ ...cfgForm, embedding_model: e.target.value })}
              />

              <div className="flex flex-col gap-2 text-xs text-[#0b3b3c]">
                <label className="inline-flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={cfgForm.offline_fallback_enabled}
                    onChange={(e) => setCfgForm({ ...cfgForm, offline_fallback_enabled: e.target.checked })}
                  />
                  {bi("Aktifkan fallback deterministik otomatis saat Ollama/Qdrant/Neo4j offline", "Enable automatic deterministic fallback when local AI services are offline")}
                </label>
                <label className="inline-flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={cfgForm.human_review_required}
                    onChange={(e) => setCfgForm({ ...cfgForm, human_review_required: e.target.checked })}
                  />
                  {bi("Wajibkan tinjauan manusia sebelum menerbitkan hasil analisis resmi", "Require human review before publishing official decisions")}
                </label>
              </div>

              <Button
                type="button"
                onClick={() => saveConfigMutation.mutate()}
                loading={saveConfigMutation.isPending}
                className="w-full"
              >
                <Save className="h-4 w-4" />
                {bi("Simpan Konfigurasi Mesin AI", "Save AI Engine Configuration")}
              </Button>
            </CardContent>
          </Card>
        </div>
      )}

      {/* TAB 4: EXPORT METRICS FOR REPORTS & IEEE */}
      {data && activeTab === "export" && (
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-base flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-[#0f766e]" />
              {bi("Ringkasan Metrik Siap Kutip untuk Laporan & Publikasi IEEE", "Publication-Ready Evaluation Summary for Reports & IEEE")}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-2">
              <Button type="button" onClick={handleCopyMarkdown}>
                <Copy className="h-4 w-4" />
                {bi("Salin Tabel Markdown", "Copy Markdown Table")}
              </Button>
              <Button type="button" variant="outline" onClick={handleDownloadJson}>
                <Download className="h-4 w-4" />
                {bi("Unduh Laporan Metrik Lengkap (.json)", "Download Full Metrics (.json)")}
              </Button>
            </div>
            <pre className="rounded-xl border border-[var(--pm-border)] bg-[#f7fbfa] p-4 text-xs overflow-x-auto text-[#0b3b3c]">
              {buildMarkdownReport()}
            </pre>
            {sm?.governance_note && (
              <Alert variant="info" title={bi("Catatan Validitas Ilmiah", "Scientific Validity Note")}>
                {sm.governance_note}
              </Alert>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
