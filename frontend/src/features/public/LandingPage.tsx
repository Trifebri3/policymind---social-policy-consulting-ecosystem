import { useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  CalendarClock,
  CheckCircle2,
  Compass,
  FileText,
  GitBranch,
  HelpCircle,
  MapPin,
  Play,
  ShieldAlert,
  Sparkles,
  Users,
  Workflow,
} from "lucide-react";
import { BrandLogo } from "@/components/ui/BrandLogo";
import { LanguageSwitcher } from "@/components/ui/LanguageSwitcher";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { DeepPredictionResult } from "@/components/visualizations/GrassrootsDrilldownPanel";
import { apiClient } from "@/lib/api-client";
import { useTranslation } from "@/lib/i18n";
import { useAuthStore } from "@/stores/auth-store";

const PRESET_SCENARIOS = [
  {
    id: "flood",
    labelId: "Banjir & Sampah DAS",
    labelEn: "Flooding & Watershed Waste",
    text: "Mengapa banjir dan penumpukan sampah di Kabupaten Bandung terus berulang dan merusak ekonomi warga?",
  },
  {
    id: "solar",
    labelId: "Energi Surya (PLTS) Desa",
    labelEn: "Rural Solar Energy (PLTS)",
    text: "Pemasangan energi surya PLTS komunal di desa pedesaan untuk UMKM dan posyandu — apa risiko barunya?",
  },
  {
    id: "food",
    labelId: "Gagal Panen & Stunting",
    labelEn: "Crop Failure & Stunting",
    text: "Banyak petani mengalami gagal panen akibat perubahan pola hujan dan meningkatkan kerawanan pangan serta stunting balita.",
  },
];

export function LandingPage() {
  const { bi } = useTranslation();
  const isAuthenticated = useAuthStore((s) => Boolean(s.user));

  const [simInput, setSimInput] = useState(PRESET_SCENARIOS[0].text);
  const [simLoading, setSimLoading] = useState(false);
  const [simResult, setSimResult] = useState<DeepPredictionResult | null>(null);
  const [simError, setSimError] = useState<string | null>(null);

  const runSimulation = async (customText?: string) => {
    const query = (customText ?? simInput).trim();
    if (!query) return;
    if (customText) setSimInput(customText);
    setSimLoading(true);
    setSimError(null);
    try {
      const resp = await apiClient.post<DeepPredictionResult>("/classification/predict-deep", { text: query });
      setSimResult(resp.data);
    } catch {
      setSimError(
        bi(
          "Simulasi sementara tidak dapat terhubung ke server AI. Silakan coba lagi beberapa saat.",
          "Could not reach the AI engine right now. Please try again in a moment."
        )
      );
    } finally {
      setSimLoading(false);
    }
  };

  const fiveW1H = [
    {
      code: "WHAT",
      title: bi("Apa itu POLICYMIND?", "What is POLICYMIND?"),
      icon: HelpCircle,
      color: "text-[#0f766e] bg-[#f0fdfa] border-[#99f6e4]",
      body: bi(
        "Platform kecerdasan keputusan berbasis Agentic NLP, System Thinking (Causal Loop Diagram), dan Analitik SDGs yang mengubah cerita persoalan lapangan menjadi peta akar masalah, strategi program, serta draft dokumen PDF/DOCX.",
        "An Agentic NLP, System Thinking (CLD), and SDG Analytics decision platform that turns field issues into root-cause maps, program strategies, and executive PDF/DOCX reports."
      ),
    },
    {
      code: "WHO",
      title: bi("Siapa Penggunanya?", "Who Is It For?"),
      icon: Users,
      color: "text-[#1d4ed8] bg-[#eff6ff] border-[#bfdbfe]",
      body: bi(
        "Dirancang khusus untuk pengguna nonteknis: Direktur & staf program NGO, Bappeda/Pemda, lembaga filantropi, peneliti kebijakan, hingga fasilitator lapangan — tanpa harus memahami istilah teknis AI.",
        "Built for non-technical practitioners: NGO directors, program officers, local governments, philanthropies, policy researchers, and field facilitators."
      ),
    },
    {
      code: "WHY",
      title: bi("Mengapa Dibutuhkan?", "Why Does It Matter?"),
      icon: Compass,
      color: "text-[#b45309] bg-[#fffbeb] border-[#fde68a]",
      body: bi(
        "Chatbot biasa sering mengarang referensi dan hanya melihat gejala permukaan. POLICYMIND menelusuri akar masalah hingga level grassroots, memetakan titik temu paling fundamental (#1–#3), dan memprediksi risiko masalah baru dari sebuah program.",
        "Generic chatbots hallucinate citations and treat symptoms. POLICYMIND drills down to grassroots causes, ranks fundamental hubs (#1–#3), and predicts second-order program risks."
      ),
    },
    {
      code: "WHEN",
      title: bi("Kapan Digunakan?", "When Should You Use It?"),
      icon: CalendarClock,
      color: "text-[#7e22ce] bg-[#faf5ff] border-[#e9d5ff]",
      body: bi(
        "Saat merancang proposal program baru, mengevaluasi efektivitas program tahun sebelumnya, menyusun policy brief donor, atau memetakan krisis berulang (banjir, gagal panen, sampah, energi desa, stunting).",
        "When designing new program proposals, evaluating prior programs, drafting donor policy briefs, or tackling recurring crises (floods, crop failure, waste, rural energy, stunting)."
      ),
    },
    {
      code: "WHERE",
      title: bi("Di Mana Bekerja?", "Where Does It Operate?"),
      icon: MapPin,
      color: "text-[#15803d] bg-[#f0fdf4] border-[#bbf7d0]",
      body: bi(
        "Mencakup skala mikro desa/kecamatan (grassroots) hingga kabupaten/provinsi dan pembandingan global. Mendukung arsitektur local-first offline maupun server cloud dengan penyimpanan MySQL.",
        "Works from village/district grassroots up to provincial and global benchmarks, supporting both local-first offline deployment and cloud MySQL servers."
      ),
    },
    {
      code: "HOW",
      title: bi("Bagaimana Cara Kerjanya?", "How Does It Work?"),
      icon: Workflow,
      color: "text-[#0b3b3c] bg-[#f1f5f9] border-[#cbd5e1]",
      body: bi(
        "Cukup ikuti 7 langkah terpandu di satu ruang kerja: 1. Ceritakan Isu → 2. Pahami Konteks → 3. Temukan Peta Masalah & SDGs → 4. Rencanakan Program → 5. Bandingkan Strategi → 6. Tetapkan Keputusan → 7. Unduh PDF/DOCX.",
        "Follow 7 guided steps in one workspace: 1. Describe → 2. Understand → 3. Discover Visual Maps → 4. Plan Program → 5. Compare Strategies → 6. Approve → 7. Export PDF/DOCX."
      ),
    },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-b from-white via-[#f7fbfa] to-white text-[#0b3b3c]">
      {/* Sticky Public Header */}
      <header className="sticky top-0 z-30 border-b border-[var(--pm-border)] bg-white/90 backdrop-blur-md">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2.5">
            <BrandLogo />
          </Link>

          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-[#5b7876]">
            <a href="#tentang-5w1h" className="hover:text-[#0f766e] transition">
              {bi("Tentang (5W+1H)", "About (5W+1H)")}
            </a>
            <a href="#simulasi" className="hover:text-[#0f766e] transition">
              {bi("Simulasi Langsung", "Live Simulation")}
            </a>
            <a href="#alur-kerja" className="hover:text-[#0f766e] transition">
              {bi("Cara Kerja 7 Tahap", "7-Step Workflow")}
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            <LanguageSwitcher />
            {isAuthenticated ? (
              <Link to="/app/overview">
                <Button size="sm">
                  {bi("Buka Workspace", "Open Workspace")}
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
            ) : (
              <>
                <Link to="/login">
                  <Button variant="outline" size="sm">
                    {bi("Masuk", "Sign In")}
                  </Button>
                </Link>
                <Link to="/register">
                  <Button size="sm">
                    {bi("Buat Akun", "Create Account")}
                  </Button>
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* HERO SECTION */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6 pt-12 pb-16 sm:pt-16 sm:pb-20">
        <div className="max-w-3xl mx-auto text-center space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-[#99f6e4] bg-[#f0fdfa] px-4 py-1.5 text-xs font-bold text-[#0f766e]">
            <Sparkles className="h-3.5 w-3.5" />
            {bi("Agentic NLP • System Thinking • SDG Interlinkages", "Agentic NLP • System Thinking • SDG Interlinkages")}
          </div>

          <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-[#0b3b3c] leading-tight">
            {bi(
              "Ubah Persoalan Lapangan Menjadi Keputusan & Program Berbasis Bukti",
              "Turn Complex Field Issues into Evidence-Grounded Programs & Decisions"
            )}
          </h1>

          <p className="text-base sm:text-lg text-[#5b7876] leading-relaxed">
            {bi(
              "POLICYMIND membantu NGO, pemerintah daerah, dan peneliti memetakan akar masalah hingga tingkat grassroots, mengantisipasi risiko efek samping program, dan menghasilkan laporan PDF/DOCX eksekutif dalam satu ruang kerja.",
              "POLICYMIND helps NGOs, local governments, and researchers map grassroots root causes, anticipate second-order program risks, and export executive PDF/DOCX reports in one unified workspace."
            )}
          </p>

          <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
            <a href="#simulasi">
              <Button size="lg" className="px-6">
                <Play className="h-4 w-4" />
                {bi("Coba Simulasi AI (Tanpa Login)", "Try Live AI Simulation (No Login)")}
              </Button>
            </a>
            <Link to={isAuthenticated ? "/app/overview" : "/register"}>
              <Button variant="outline" size="lg" className="px-6 bg-white">
                {isAuthenticated ? bi("Masuk ke Workspace", "Go to Workspace") : bi("Buat Akun Gratis →", "Create Free Account →")}
              </Button>
            </Link>
          </div>

          {/* Verified Capability Trust Strip */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-8">
            {[
              { val: "3.345+", lbl: bi("Korpus Riset & Berita", "Research & News Corpus") },
              { val: "92,22%", lbl: bi("Macro F1 Prediktor", "Predictor Macro F1") },
              { val: "7 Tahap", lbl: bi("Alur Kerja Terpandu", "Guided NGO Workflow") },
              { val: "PDF & DOCX", lbl: bi("Laporan Sampul + TOC", "Executive Cover Reports") },
            ].map((s) => (
              <div key={s.lbl} className="rounded-2xl border border-[var(--pm-border)] bg-white p-3.5 shadow-sm">
                <p className="text-xl font-extrabold text-[#0f766e]">{s.val}</p>
                <p className="text-xs text-[#5b7876] mt-0.5">{s.lbl}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 5W + 1H SECTION */}
      <section id="tentang-5w1h" className="mx-auto max-w-7xl px-4 sm:px-6 py-14 border-t border-[var(--pm-border)]">
        <div className="text-center max-w-2xl mx-auto mb-10 space-y-2">
          <Badge variant="info">5W + 1H POLICYMIND</Badge>
          <h2 className="text-2xl sm:text-3xl font-bold text-[#0b3b3c]">
            {bi("Kenali POLICYMIND Sebelum Membuat Akun", "Understand POLICYMIND Before Creating an Account")}
          </h2>
          <p className="text-sm text-[#5b7876]">
            {bi(
              "Semua yang perlu Anda ketahui tentang tujuan, pengguna, manfaat, dan cara kerja ekosistem ini.",
              "Everything you need to know about what it does, who it serves, and how it works."
            )}
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {fiveW1H.map((item) => {
            const Icon = item.icon;
            return (
              <Card key={item.code} className="hover:shadow-md transition">
                <CardHeader className="pb-2">
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-extrabold ${item.color}`}>
                      <Icon className="h-3.5 w-3.5" />
                      {item.code}
                    </span>
                  </div>
                  <CardTitle className="text-base">{item.title}</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-[#5b7876] leading-relaxed">{item.body}</p>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </section>

      {/* LIVE INTERACTIVE SIMULATION SANDBOX (NO LOGIN NEEDED!) */}
      <section id="simulasi" className="mx-auto max-w-7xl px-4 sm:px-6 py-14 border-t border-[var(--pm-border)]">
        <div className="rounded-3xl border-2 border-[#99f6e4] bg-gradient-to-br from-[#f0fdfa] via-white to-[#f7fbfa] p-6 sm:p-8 shadow-sm space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="space-y-1 max-w-2xl">
              <div className="inline-flex items-center gap-1.5 rounded-full bg-[#0f766e] text-white px-3 py-1 text-xs font-bold">
                <Play className="h-3 w-3" />
                {bi("SIMULASI LANGSUNG • TANPA LOGIN", "LIVE SANDBOX • NO LOGIN REQUIRED")}
              </div>
              <h2 className="text-2xl font-bold text-[#0b3b3c]">
                {bi("Coba Mesin Prediksi Akar Masalah & Risiko Baru Sekarang", "Test the Root-Cause & Second-Order Risk Predictor Now")}
              </h2>
              <p className="text-sm text-[#5b7876]">
                {bi(
                  "Pilih salah satu contoh kasus di bawah atau ketik persoalan lapangan Anda sendiri untuk melihat bagaimana mesin AI POLICYMIND memprediksi domain, akar masalah, rekomendasi program, dan risiko lanjutan.",
                  "Pick a sample scenario or type your own field issue to see POLICYMIND predict cross-sector domains, shared root causes, program options, and second-order risks."
                )}
              </p>
            </div>
          </div>

          {/* Preset Scenario Chips */}
          <div className="flex flex-wrap gap-2">
            {PRESET_SCENARIOS.map((sc) => (
              <button
                key={sc.id}
                type="button"
                onClick={() => runSimulation(sc.text)}
                className="rounded-xl border border-[#99f6e4] bg-white hover:bg-[#0f766e] hover:text-white px-3.5 py-2 text-xs font-semibold text-[#0b3b3c] transition shadow-sm"
              >
                ✨ {bi(sc.labelId, sc.labelEn)}
              </button>
            ))}
          </div>

          {/* Input Bar */}
          <div className="flex flex-col sm:flex-row gap-3">
            <input
              type="text"
              value={simInput}
              onChange={(e) => setSimInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") runSimulation();
              }}
              placeholder={bi("Ceritakan persoalan sosial/lingkungan yang ingin disimulasikan...", "Describe a social or environmental issue to simulate...")}
              className="flex-1 rounded-xl border border-[#cbe2de] bg-white px-4 py-3 text-sm text-[#0b3b3c] focus:outline-none focus:ring-2 focus:ring-[#0f766e]"
            />
            <Button size="lg" onClick={() => runSimulation()} loading={simLoading} className="shrink-0">
              <Sparkles className="h-4 w-4" />
              {bi("Jalankan Simulasi", "Run Simulation")}
            </Button>
          </div>

          {simError && (
            <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700">{simError}</div>
          )}

          {/* Live Simulation Result */}
          {simResult && (
            <div className="space-y-4 pt-2">
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                {/* 1. Predicted Domains + Shared Root Cause */}
                <Card>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm flex items-center gap-1.5">
                      <GitBranch className="h-4 w-4 text-[#0f766e]" />
                      {bi("1. Prediksi Domain & Akar Masalah", "1. Predicted Domains & Root Cause")}
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3 text-xs">
                    <div className="flex flex-wrap gap-1.5">
                      {simResult.predicted_domains.slice(0, 4).map((d) => (
                        <span key={d.domain} className="rounded-lg bg-[#f0fdfa] border border-[#99f6e4] px-2 py-1 font-bold text-[#0b3b3c]">
                          {d.domain.replace("_", " ").toUpperCase()} {(d.score * 100).toFixed(0)}%
                        </span>
                      ))}
                    </div>
                    {simResult.shared_root_causes[0] && (
                      <div className="rounded-xl bg-[#f0fdf4] border border-[#bbf7d0] p-2.5 space-y-1">
                        <p className="font-bold text-[#14532d]">{simResult.shared_root_causes[0].root_cause}</p>
                        <p className="text-[#166534]">
                          {bi("Menyelesaikan:", "Resolves:")} {simResult.shared_root_causes[0].solves_issues.join(" • ")}
                        </p>
                      </div>
                    )}
                  </CardContent>
                </Card>

                {/* 2. Auto Program Recommendation */}
                <Card>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm flex items-center gap-1.5">
                      <CheckCircle2 className="h-4 w-4 text-[#0f766e]" />
                      {bi("2. Rekomendasi Program & Anggaran", "2. Recommended Program & Budget")}
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-2 text-xs">
                    {simResult.recommended_programs[0] && (
                      <>
                        <p className="font-bold text-[#0b3b3c] text-sm">{simResult.recommended_programs[0].name}</p>
                        <p className="text-[#5b7876]">{simResult.recommended_programs[0].objective}</p>
                        <div className="rounded-lg bg-[#f7fbfa] border border-[var(--pm-border)] p-2 font-semibold text-[#0f766e]">
                          Rp {simResult.recommended_programs[0].budget_idr.toLocaleString("id-ID")} •{" "}
                          {simResult.recommended_programs[0].duration_months} {bi("bulan", "months")}
                        </div>
                      </>
                    )}
                  </CardContent>
                </Card>

                {/* 3. Predicted Second-Order Risk */}
                <Card>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm flex items-center gap-1.5 text-[#9a3412]">
                      <ShieldAlert className="h-4 w-4 text-[#ea580c]" />
                      {bi("3. Prediksi Masalah Baru (Antisipasi)", "3. Predicted Second-Order Risk")}
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-2 text-xs">
                    {simResult.second_order_risks[0] && (
                      <div className="rounded-xl bg-[#fff7ed] border border-[#fed7aa] p-2.5 space-y-1.5">
                        <p className="font-bold text-[#9a3412] flex items-center gap-1">
                          <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                          {simResult.second_order_risks[0].new_problem}
                        </p>
                        <p className="text-[#7c2d12]">
                          <strong>{bi("Mitigasi:", "Mitigation:")}</strong> {simResult.second_order_risks[0].mitigation}
                        </p>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </div>

              {/* Conversion CTA after Simulation */}
              <div className="rounded-2xl bg-[#0b3b3c] text-white p-5 flex flex-col sm:flex-row items-center justify-between gap-4">
                <div className="space-y-1">
                  <p className="text-sm font-bold flex items-center gap-2">
                    <FileText className="h-4 w-4 text-[#5eead4]" />
                    {bi(
                      "Ingin membuka Peta Sebab-Akibat Interaktif (CLD), Matriks SDGs, & Ekspor Laporan PDF/DOCX?",
                      "Want to unlock Interactive CLD Maps, SDG Matrices, and Executive PDF/DOCX Reports?"
                    )}
                  </p>
                  <p className="text-xs text-[#ccfbf1]">
                    {bi(
                      "Buat akun atau masuk ke workspace untuk menyimpan analisis, mengunggah dokumen NGO Anda, dan mengunduh dokumen resmi.",
                      "Create an account or sign in to save analyses, upload organization documents, and export formal reports."
                    )}
                  </p>
                </div>
                <div className="flex gap-2 shrink-0">
                  <Link to="/register">
                    <Button className="bg-[#14b8a6] hover:bg-[#0d9488] text-white">
                      {bi("Buat Akun Sekarang →", "Create Account →")}
                    </Button>
                  </Link>
                  <Link to="/login">
                    <Button variant="outline" className="bg-white text-[#0b3b3c] border-white">
                      {bi("Masuk", "Sign In")}
                    </Button>
                  </Link>
                </div>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* 7-STEP GUIDED WORKFLOW PREVIEW */}
      <section id="alur-kerja" className="mx-auto max-w-7xl px-4 sm:px-6 py-14 border-t border-[var(--pm-border)]">
        <div className="text-center max-w-2xl mx-auto mb-10 space-y-2">
          <Badge variant="success">{bi("ALUR KERJA TERPADU", "UNIFIED WORKFLOW")}</Badge>
          <h2 className="text-2xl sm:text-3xl font-bold text-[#0b3b3c]">
            {bi("7 Langkah Mudah dari Masalah hingga Dokumen Final", "7 Simple Steps from Field Problem to Final Document")}
          </h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-7 gap-3">
          {[
            { n: "1", t: bi("Ceritakan", "Describe"), d: bi("Ketik isu bebas & unggah dokumen", "Type issue & attach docs") },
            { n: "2", t: bi("Pahami", "Understand"), d: bi("AI rangkum konteks & wilayah", "AI maps context & scope") },
            { n: "3", t: bi("Temukan", "Discover"), d: bi("Peta CLD, Rank #1–#3 & SDGs", "CLD map, Rank #1–#3 & SDGs") },
            { n: "4", t: bi("Rencanakan", "Plan"), d: bi("Rekomendasi program & anggaran", "Auto program & budget") },
            { n: "5", t: bi("Bandingkan", "Compare"), d: bi("Vs program lama & risiko baru", "Vs prior programs & risks") },
            { n: "6", t: bi("Tetapkan", "Approve"), d: bi("Tinjauan & persetujuan manusia", "Human review & approval") },
            { n: "7", t: bi("Hasilkan", "Export"), d: bi("Unduh PDF/DOCX + Sampul & TOC", "Export PDF/DOCX + Cover") },
          ].map((st) => (
            <div key={st.n} className="rounded-2xl border border-[var(--pm-border)] bg-white p-4 text-center space-y-1.5 shadow-sm">
              <div className="mx-auto h-8 w-8 rounded-full bg-[#0f766e] text-white font-extrabold text-sm flex items-center justify-center">
                {st.n}
              </div>
              <p className="text-sm font-bold text-[#0b3b3c]">{st.t}</p>
              <p className="text-xs text-[#5b7876]">{st.d}</p>
            </div>
          ))}
        </div>
      </section>

      {/* FOOTER */}
      <footer className="border-t border-[var(--pm-border)] bg-white py-8">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[#5b7876]">
          <div className="flex items-center gap-2">
            <strong className="text-[#0b3b3c]">POLICYMIND</strong> • Social Policy Consulting & Decision Intelligence Ecosystem
          </div>
          <div className="flex items-center gap-4">
            <Link to="/login" className="hover:text-[#0f766e] font-semibold">
              {bi("Masuk", "Sign In")}
            </Link>
            <Link to="/register" className="hover:text-[#0f766e] font-semibold">
              {bi("Buat Akun", "Create Account")}
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
