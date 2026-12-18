import React, { useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowRight, BookOpen, Info } from "lucide-react";
import { Badge, Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useTranslation } from "@/lib/i18n";

interface SdgAnalyticsSuiteProps {
  isDemoData?: boolean;
}

interface MatrixTargetMeta {
  code: string;
  sdgNumber: number;
  shortId: string;
  shortEn: string;
  fullId: string;
  fullEn: string;
  plainId: string;
  plainEn: string;
  color: string;
}

const MATRIX_TARGETS: MatrixTargetMeta[] = [
  {
    code: "1.1",
    sdgNumber: 1,
    shortId: "Kemiskinan",
    shortEn: "Poverty",
    fullId: "Hapus Kemiskinan Ekstrem",
    fullEn: "Eradicate Extreme Poverty",
    plainId: "Meningkatkan pendapatan keluarga rentan & jaring pengaman sosial.",
    plainEn: "Boost vulnerable household income & social protection.",
    color: "#e5243b",
  },
  {
    code: "2.1",
    sdgNumber: 2,
    shortId: "Pangan",
    shortEn: "Food",
    fullId: "Ketahanan Pangan & Tani",
    fullEn: "Food Security & Farming",
    plainId: "Mencegah gagal panen dan menjamin akses pangan bergizi sepanjang tahun.",
    plainEn: "Prevent crop failure and ensure year-round nutritious food.",
    color: "#dda63a",
  },
  {
    code: "6.4",
    sdgNumber: 6,
    shortId: "Air Bersih",
    shortEn: "Clean Water",
    fullId: "Efisiensi Air & Sungai",
    fullEn: "Water Efficiency & Rivers",
    plainId: "Menjaga ketersediaan air bersih & mencegah pencemaran sungai.",
    plainEn: "Secure clean water availability & prevent river pollution.",
    color: "#26bde2",
  },
  {
    code: "11.5",
    sdgNumber: 11,
    shortId: "Tahan Banjir",
    shortEn: "Resilience",
    fullId: "Permukiman Tangguh Bencana",
    fullEn: "Disaster-Resilient Settlements",
    plainId: "Mengurangi kerugian ekonomi & jumlah warga terdampak banjir.",
    plainEn: "Reduce flood economic losses and affected residents.",
    color: "#fd9d24",
  },
  {
    code: "13.1",
    sdgNumber: 13,
    shortId: "Iklim",
    shortEn: "Climate",
    fullId: "Adaptasi Perubahan Iklim",
    fullEn: "Climate Resilience",
    plainId: "Kesiapsiagaan menghadapi curah hujan ekstrem, kekeringan, & peringatan dini.",
    plainEn: "Preparedness for extreme rainfall, drought, & early warning.",
    color: "#3f7e44",
  },
  {
    code: "15.1",
    sdgNumber: 15,
    shortId: "Hutan & DAS",
    shortEn: "Forest & DAS",
    fullId: "Konservasi Hutan & DAS",
    fullEn: "Forest & Watershed Conservation",
    plainId: "Memulihkan tutupan pohon hulu agar tanah menyerap air dan menahan erosi.",
    plainEn: "Restore upstream forest cover for water absorption and erosion control.",
    color: "#56c02b",
  },
];

const SDG_GOALS = [
  { id: 1, code: "1.1", color: "#e5243b", titleId: "Tanpa Kemiskinan", titleEn: "No Poverty", descId: "Menghapus kemiskinan ekstrem dan memperkuat ketahanan ekonomi keluarga rentan.", descEn: "Eradicate extreme poverty and strengthen vulnerable household resilience.", active: true },
  { id: 2, code: "2.1", color: "#dda63a", titleId: "Tanpa Kelaparan", titleEn: "Zero Hunger", descId: "Menjamin ketahanan pangan desa dan produktivitas petani kecil.", descEn: "Ensure village food security and smallholder farmer productivity.", active: true },
  { id: 3, code: "3.3", color: "#4c9f38", titleId: "Kesehatan Baik", titleEn: "Good Health", descId: "Mengurangi risiko penyakit menular akibat genangan & sanitasi buruk.", descEn: "Reduce waterborne disease risks from flooding and poor sanitation.", active: false },
  { id: 4, code: "4.1", color: "#c5192d", titleId: "Pendidikan Berkualitas", titleEn: "Quality Education", descId: "Menjaga keberlanjutan akses sekolah saat bencana.", descEn: "Maintain school continuity during climate disruptions.", active: false },
  { id: 5, code: "5.5", color: "#ff3a21", titleId: "Kesetaraan Gender", titleEn: "Gender Equality", descId: "Pelibatan perempuan kepala keluarga dalam perencanaan program.", descEn: "Engage women-headed households in program planning.", active: false },
  { id: 6, code: "6.4", color: "#26bde2", titleId: "Air Bersih & Sanitasi", titleEn: "Clean Water", descId: "Efisiensi tata kelola air dan pencegahan pencemaran sungai.", descEn: "Water management efficiency and river pollution prevention.", active: true },
  { id: 7, code: "7.2", color: "#fcc30b", titleId: "Energi Bersih", titleEn: "Clean Energy", descId: "Transisi energi ramah lingkungan di tingkat komunitas.", descEn: "Community-level clean energy transition.", active: false },
  { id: 8, code: "8.3", color: "#a21942", titleId: "Pertumbuhan Ekonomi", titleEn: "Decent Work", descId: "Penciptaan mata pencaharian hijau bagi pemuda & petani.", descEn: "Green livelihood creation for youth and farmers.", active: false },
  { id: 9, code: "9.5", color: "#fd6925", titleId: "Inovasi & Infrastruktur", titleEn: "Industry & Innovation", descId: "Infrastruktur drainase tangguh dan pemantauan berbasis data.", descEn: "Resilient drainage infrastructure and data-driven monitoring.", active: true },
  { id: 10, code: "10.2", color: "#dd1367", titleId: "Kurangi Kesenjangan", titleEn: "Reduced Inequalities", descId: "Inklusi sosial bagi masyarakat bantaran sungai & desa terpencil.", descEn: "Social inclusion for riverbank and remote rural communities.", active: false },
  { id: 11, code: "11.5", color: "#fd9d24", titleId: "Kota & Permukiman Tangguh", titleEn: "Sustainable Cities", descId: "Mengurangi dampak kerugian ekonomi dan korban jiwa akibat banjir.", descEn: "Reduce flood economic losses and disaster vulnerability.", active: true },
  { id: 12, code: "12.5", color: "#bf8b2e", titleId: "Konsumsi Bertanggung Jawab", titleEn: "Responsible Consumption", descId: "Pengurangan sampah plastik melalui bank sampah warga.", descEn: "Reduce plastic waste via community waste banks.", active: false },
  { id: 13, code: "13.1", color: "#3f7e44", titleId: "Penanganan Perubahan Iklim", titleEn: "Climate Action", descId: "Adaptasi perubahan pola hujan dan sistem peringatan dini.", descEn: "Adaptation to shifting rainfall and early warning systems.", active: true },
  { id: 14, code: "14.1", color: "#0a97d9", titleId: "Ekosistem Lautan", titleEn: "Life Below Water", descId: "Mengurangi aliran sampah plastik dari sungai menuju laut.", descEn: "Reduce river-borne plastic leakage into marine ecosystems.", active: false },
  { id: 15, code: "15.1", color: "#56c02b", titleId: "Ekosistem Daratan", titleEn: "Life on Land", descId: "Konservasi hutan hulu dan restorasi daerah aliran sungai (DAS).", descEn: "Upstream forest conservation and watershed restoration.", active: true },
  { id: 16, code: "16.6", color: "#00689d", titleId: "Kelembagaan Tangguh", titleEn: "Strong Institutions", descId: "Tata kelola kolaboratif antara NGO, desa, dan pemda.", descEn: "Collaborative governance across NGOs, villages, and local gov.", active: false },
  { id: 17, code: "17.17", color: "#19486a", titleId: "Kemitraan Tujuan", titleEn: "Partnerships", descId: "Mobilisasi pendanaan dan kemitraan multipihak.", descEn: "Multi-stakeholder funding and partnerships.", active: false },
];

// Synergy / Trade-off scores (-100 to +100)
const INTERLINKAGE_MATRIX: number[][] = [
  [100, 74, 48, 62, 35, 42],
  [74, 100, 58, 44, -22, 51],
  [48, 58, 100, 79, 68, 84],
  [62, 44, 79, 100, 86, 72],
  [35, -22, 68, 86, 100, 88],
  [42, 51, 84, 72, 88, 100],
];

// Predictor p-value / significance matrix (<= 0.05 = strong predictor, highlighted green)
const PREDICTOR_MATRIX: number[][] = [
  [1.0, 0.021, 0.145, 0.032, 0.21, 0.044],
  [0.018, 1.0, 0.041, 0.18, 0.31, 0.012],
  [0.12, 0.038, 1.0, 0.009, 0.019, 0.006],
  [0.029, 0.24, 0.011, 1.0, 0.004, 0.015],
  [0.19, 0.28, 0.022, 0.005, 1.0, 0.003],
  [0.048, 0.014, 0.007, 0.016, 0.004, 1.0],
];

const TREND_DATA = [
  { year: "2018", "15.1": 0.42, "11.5": 0.38, "13.1": 0.35, "6.4": 0.46 },
  { year: "2019", "15.1": 0.45, "11.5": 0.41, "13.1": 0.39, "6.4": 0.49 },
  { year: "2020", "15.1": 0.43, "11.5": 0.37, "13.1": 0.42, "6.4": 0.47 },
  { year: "2021", "15.1": 0.48, "11.5": 0.45, "13.1": 0.47, "6.4": 0.52 },
  { year: "2022", "15.1": 0.54, "11.5": 0.51, "13.1": 0.53, "6.4": 0.58 },
  { year: "2023", "15.1": 0.59, "11.5": 0.57, "13.1": 0.6, "6.4": 0.63 },
  { year: "2024", "15.1": 0.66, "11.5": 0.64, "13.1": 0.68, "6.4": 0.69 },
  { year: "2025*", "15.1": 0.74, "11.5": 0.71, "13.1": 0.76, "6.4": 0.75 },
];

function getHeatmapColor(val: number): { bg: string; text: string } {
  if (val >= 75) return { bg: "#15803d", text: "#ffffff" };
  if (val >= 50) return { bg: "#4ade80", text: "#052e16" };
  if (val >= 20) return { bg: "#bbf7d0", text: "#14532d" };
  if (val >= 0) return { bg: "#fef08a", text: "#713f12" };
  return { bg: "#ef4444", text: "#ffffff" };
}

function polarToCartesian(cx: number, cy: number, r: number, angleDeg: number) {
  const rad = ((angleDeg - 90) * Math.PI) / 180;
  return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
}

function describeArc(cx: number, cy: number, rInner: number, rOuter: number, startAngle: number, endAngle: number) {
  const p1 = polarToCartesian(cx, cy, rOuter, endAngle);
  const p2 = polarToCartesian(cx, cy, rOuter, startAngle);
  const p3 = polarToCartesian(cx, cy, rInner, startAngle);
  const p4 = polarToCartesian(cx, cy, rInner, endAngle);
  const largeArc = endAngle - startAngle <= 180 ? "0" : "1";
  return `M ${p1.x} ${p1.y} A ${rOuter} ${rOuter} 0 ${largeArc} 0 ${p2.x} ${p2.y} L ${p3.x} ${p3.y} A ${rInner} ${rInner} 0 ${largeArc} 1 ${p4.x} ${p4.y} Z`;
}

export const SdgAnalyticsSuite: React.FC<SdgAnalyticsSuiteProps> = ({ isDemoData = true }) => {
  const { bi, language } = useTranslation();
  const lang = language;

  const [selectedGoalId, setSelectedGoalId] = useState<number>(15);
  const [activeTab, setActiveTab] = useState<"interlinkage" | "predictors">("interlinkage");
  const [selectedCell, setSelectedCell] = useState<{ r: number; c: number }>({ r: 5, c: 4 }); // 15.1 <-> 13.1 (+88)

  const selectedGoal = SDG_GOALS.find((g) => g.id === selectedGoalId) || SDG_GOALS[14];

  const rowMeta = MATRIX_TARGETS[selectedCell.r];
  const colMeta = MATRIX_TARGETS[selectedCell.c];
  const cellScore = INTERLINKAGE_MATRIX[selectedCell.r][selectedCell.c];

  const explainCell = () => {
    const rName = `${lang === "id" ? rowMeta.fullId : rowMeta.fullEn} (${rowMeta.code})`;
    const cName = `${lang === "id" ? colMeta.fullId : colMeta.fullEn} (${colMeta.code})`;
    if (selectedCell.r === selectedCell.c) {
      return bi(
        `Ini adalah target yang sama (${rName}), sehingga nilainya selalu 100. Klik kotak lain untuk melihat hubungan antar dua target berbeda.`,
        `This compares ${rName} with itself (always 100). Click another cell to inspect the link between two different targets.`
      );
    }
    if (cellScore < 0) {
      return bi(
        `Potensi Benturan / Trade-off (${cellScore}): Program pada ${rName} berisiko bertabrakan dengan ${cName} jika tidak dirancang hati-hati (contoh: perluasan lahan pangan secara konvensional dapat menaikkan risiko iklim). Solusinya: gunakan pendekatan ramah lingkungan / regeneratif.`,
        `Potential Trade-off (${cellScore}): Efforts on ${rName} may conflict with ${cName} unless carefully mitigated (e.g., conventional farm expansion can raise climate risk). Use regenerative approaches.`
      );
    }
    if (cellScore >= 75) {
      return bi(
        `Sinergi Sangat Kuat (+${cellScore}): Memperbaiki ${rName} secara langsung mendorong keberhasilan ${cName}. Satu program terpadu dapat menuntaskan kedua target ini secara bersamaan.`,
        `Strong Synergy (+${cellScore}): Improving ${rName} directly accelerates ${cName}. One integrated program can advance both targets together.`
      );
    }
    return bi(
      `Saling Mendukung (+${cellScore}): Kemajuan pada ${rName} memberi dampak positif terhadap ${cName}. Kombinasi program lintas sektor akan melipatgandakan manfaat di lapangan.`,
      `Mutually Supportive (+${cellScore}): Progress on ${rName} positively supports ${cName}. Cross-sector coordination amplifies field impact.`
    );
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={isDemoData ? "info" : "success"}>
            {isDemoData
              ? bi("ANALITIK SDGs", "SDG ANALYTICS")
              : bi("TERVERIFIKASI", "VERIFIED")}
          </Badge>
          <span className="text-xs text-[#5b7876]">
            {bi(
              "Kode seperti 1.1, 2.1, 15.1 adalah kode resmi Target Tujuan Pembangunan Berkelanjutan (SDGs PBB). Klik kotak angka di tabel untuk membaca artinya.",
              "Codes like 1.1, 2.1, 15.1 are official UN SDG Target numbers. Click any cell in the matrix to read its plain-language meaning."
            )}
          </span>
        </div>
      </div>

      {/* Main 2-column layout: Wheel + Matrix */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4 items-stretch">
        {/* STEP 1: SDG TARGET WHEEL */}
        <Card className="xl:col-span-4 flex flex-col">
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between">
              <span className="rounded-lg bg-[#0f766e] text-white text-xs font-semibold px-2.5 py-1">
                1. {bi("Pilih Target SDGs", "Select Targets")}
              </span>
              <ArrowRight className="h-4 w-4 text-[#0f766e] hidden xl:block" />
            </div>
          </CardHeader>
          <CardContent className="flex-1 flex flex-col items-center justify-between gap-3">
            <svg viewBox="0 0 240 240" className="w-52 h-52">
              {SDG_GOALS.map((g, idx) => {
                const slice = 360 / 17;
                const start = idx * slice + 1;
                const end = (idx + 1) * slice - 1;
                const mid = (start + end) / 2;
                const labelPos = polarToCartesian(120, 120, 88, mid);
                const isSelected = g.id === selectedGoalId;
                return (
                  <g key={g.id} className="cursor-pointer" onClick={() => setSelectedGoalId(g.id)}>
                    <path
                      d={describeArc(120, 120, isSelected ? 54 : 58, isSelected ? 114 : 108, start, end)}
                      fill={g.active || isSelected ? g.color : "#e2e8f0"}
                      opacity={g.active || isSelected ? 1 : 0.65}
                      stroke={isSelected ? "#0b3b3c" : "white"}
                      strokeWidth={isSelected ? "2" : "1"}
                    />
                    <text
                      x={labelPos.x}
                      y={labelPos.y + 3.5}
                      textAnchor="middle"
                      fontSize="9.5"
                      fontWeight="800"
                      fill={g.active || isSelected ? "white" : "#64748b"}
                    >
                      {g.id}
                    </text>
                  </g>
                );
              })}
              <circle cx="120" cy="120" r="46" fill="#f7fbfa" stroke="#cbe2de" strokeWidth="1" />
              <text x="120" y="114" textAnchor="middle" fontSize="13" fontWeight="800" fill="#0b3b3c">
                SDG {selectedGoal.id}
              </text>
              <text x="120" y="131" textAnchor="middle" fontSize="10" fontWeight="600" fill="#0f766e">
                Target {selectedGoal.code}
              </text>
            </svg>

            <div className="w-full rounded-xl bg-[#f7fbfa] border border-[var(--pm-border)] p-3 text-xs space-y-1">
              <p className="font-bold text-[#0b3b3c]">
                SDG {selectedGoal.id} (Kode {selectedGoal.code}) — {lang === "id" ? selectedGoal.titleId : selectedGoal.titleEn}
              </p>
              <p className="text-[#5b7876]">
                {lang === "id" ? selectedGoal.descId : selectedGoal.descEn}
              </p>
            </div>
          </CardContent>
        </Card>

        {/* STEP 2 & 3: INTERLINKAGES MATRIX + PREDICTOR SIGNIFICANCE + TREND CHART */}
        <Card className="xl:col-span-8 flex flex-col">
          <CardHeader className="pb-2 flex flex-row flex-wrap items-center justify-between gap-2">
            <CardTitle className="text-sm font-bold text-[#0b3b3c]">
              {activeTab === "interlinkage"
                ? `2. ${bi("Matriks Keterkaitan Target SDGs (Klik Kotak untuk Penjelasan)", "SDG Interlinkages Matrix (Click Any Cell to Explain)")}`
                : `3. ${bi("Identifikasi Faktor Prediktor & Proyeksi Tren", "Identify Predictors & Trend Projection")}`}
            </CardTitle>
            <div className="flex gap-1.5">
              <button
                type="button"
                onClick={() => setActiveTab("interlinkage")}
                className={`px-3 py-1 rounded-lg text-xs font-semibold border transition ${
                  activeTab === "interlinkage"
                    ? "bg-[#0f766e] text-white border-[#0f766e]"
                    : "bg-white text-[#5b7876] border-[var(--pm-border)]"
                }`}
              >
                {bi("Matriks Keterkaitan", "Interlinkage Matrix")}
              </button>
              <button
                type="button"
                onClick={() => setActiveTab("predictors")}
                className={`px-3 py-1 rounded-lg text-xs font-semibold border transition ${
                  activeTab === "predictors"
                    ? "bg-[#0f766e] text-white border-[#0f766e]"
                    : "bg-white text-[#5b7876] border-[var(--pm-border)]"
                }`}
              >
                {bi("Prediktor & Tren", "Predictors & Trends")}
              </button>
            </div>
          </CardHeader>

          <CardContent className="flex-1 space-y-4">
            {activeTab === "interlinkage" ? (
              <div className="space-y-3">
                <div className="overflow-x-auto">
                  <table className="w-full border-collapse text-xs text-center">
                    <thead>
                      <tr>
                        <th className="p-2 text-left text-[#5b7876] font-semibold">
                          {bi("Target SDGs", "SDG Target")}
                        </th>
                        {MATRIX_TARGETS.map((t) => (
                          <th key={t.code} className="p-1.5 font-bold text-[#0b3b3c]">
                            <div className="text-[11px] font-extrabold">{t.code}</div>
                            <div className="text-[10px] font-medium text-[#5b7876]">
                              {lang === "id" ? t.shortId : t.shortEn}
                            </div>
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {MATRIX_TARGETS.map((rowT, rIdx) => (
                        <tr key={rowT.code}>
                          <td className="p-2 text-left border-t border-[#e2efed] whitespace-nowrap">
                            <span className="font-extrabold text-[#0b3b3c]">{rowT.code}</span>{" "}
                            <span className="text-[11px] font-medium text-[#335a58]">
                              {lang === "id" ? rowT.shortId : rowT.shortEn}
                            </span>
                          </td>
                          {INTERLINKAGE_MATRIX[rIdx].map((val, cIdx) => {
                            const style = getHeatmapColor(val);
                            const isPicked = selectedCell.r === rIdx && selectedCell.c === cIdx;
                            return (
                              <td
                                key={`${rIdx}-${cIdx}`}
                                onClick={() => setSelectedCell({ r: rIdx, c: cIdx })}
                                className={`p-2 font-bold border border-white rounded-sm cursor-pointer transition hover:opacity-90 ${
                                  isPicked ? "ring-2 ring-[#0b3b3c] ring-offset-1" : ""
                                }`}
                                style={{ backgroundColor: style.bg, color: style.text }}
                                title={`${rowT.code} (${rowT.shortId}) ↔ ${MATRIX_TARGETS[cIdx].code} (${MATRIX_TARGETS[cIdx].shortId}): ${val}`}
                              >
                                {val > 0 && rIdx !== cIdx ? `+${val}` : val}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Live Plain-Language Cell Inspector */}
                <div className="rounded-xl border border-[#99f6e4] bg-[#f0fdfa] p-3 text-xs space-y-1">
                  <p className="font-bold text-[#0b3b3c] flex items-center gap-1.5">
                    <Info className="h-3.5 w-3.5 text-[#0f766e]" />
                    {bi("Penjelasan Kotak Terpilih:", "Selected Cell Explanation:")}{" "}
                    <span className="text-[#0f766e]">
                      {rowMeta.code} ({lang === "id" ? rowMeta.shortId : rowMeta.shortEn}) ↔ {colMeta.code} ({lang === "id" ? colMeta.shortId : colMeta.shortEn})
                    </span>
                  </p>
                  <p className="text-[#335a58] leading-relaxed">{explainCell()}</p>
                </div>

                {/* Color Legend */}
                <div className="flex flex-wrap items-center gap-3 text-[11px] text-[#5b7876]">
                  <span className="inline-flex items-center gap-1.5">
                    <span className="w-3 h-3 rounded-sm bg-[#15803d] inline-block" />
                    {bi("+75 s/d +100: Sinergi Sangat Kuat", "+75 to +100: Strong Synergy")}
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="w-3 h-3 rounded-sm bg-[#4ade80] inline-block" />
                    {bi("+50 s/d +74: Saling Mendukung", "+50 to +74: Supportive")}
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="w-3 h-3 rounded-sm bg-[#ef4444] inline-block" />
                    {bi("Minus (-): Potensi Benturan (Trade-off)", "Negative (-): Potential Trade-off")}
                  </span>
                </div>
              </div>
            ) : (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {/* Causal Predictor p-value Matrix */}
                <div>
                  <p className="text-xs font-semibold text-[#0b3b3c] mb-1">
                    {bi("Target Mana yang Paling Memengaruhi Target Lain? (Hijau = Pengaruh Kuat)", "Which Targets Strongly Predict Others? (Green = Strong Predictor)")}
                  </p>
                  <p className="text-[11px] text-[#5b7876] mb-2">
                    {bi("Nilai kecil (≤ 0.05, warna hijau) menandakan faktor pendorong utama secara statistik.", "Small p-values (≤ 0.05, green) indicate statistically significant drivers.")}
                  </p>
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-[11px] text-center">
                      <thead>
                        <tr>
                          <th className="p-1.5 text-left text-[#5b7876]">{bi("Target", "Target")}</th>
                          {MATRIX_TARGETS.map((t) => (
                            <th key={t.code} className="p-1 font-bold text-[#0b3b3c]">
                              <div>{t.code}</div>
                              <div className="text-[9px] font-normal text-[#5b7876]">
                                {lang === "id" ? t.shortId : t.shortEn}
                              </div>
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {MATRIX_TARGETS.map((rowT, rIdx) => {
                          const isHighlightRow = rowT.code === "15.1" || rowT.code === selectedGoal.code;
                          return (
                            <tr
                              key={rowT.code}
                              className={isHighlightRow ? "ring-2 ring-[#dc2626] ring-inset" : ""}
                            >
                              <td className="p-1.5 text-left font-bold text-[#0b3b3c] whitespace-nowrap">
                                {rowT.code} <span className="text-[10px] font-normal text-[#5b7876]">{lang === "id" ? rowT.shortId : rowT.shortEn}</span>
                              </td>
                              {PREDICTOR_MATRIX[rIdx].map((pval, cIdx) => {
                                const isSig = pval <= 0.05 && rIdx !== cIdx;
                                return (
                                  <td
                                    key={`${rIdx}-${cIdx}`}
                                    className="p-1.5 border border-white font-semibold"
                                    style={{
                                      backgroundColor: isSig ? "#16a34a" : "#f1f5f9",
                                      color: isSig ? "#ffffff" : "#475569",
                                    }}
                                  >
                                    {pval === 1 ? "—" : pval.toFixed(3)}
                                  </td>
                                );
                              })}
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* Recharts Predictor Trajectory */}
                <div>
                  <p className="text-xs font-semibold text-[#0b3b3c] mb-2">
                    {bi("Tren Capaian Target SDGs (2018–2025*)", "SDG Target Progress Trends (2018–2025*)")}
                  </p>
                  <div className="h-56 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={TREND_DATA}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2efed" />
                        <XAxis dataKey="year" tick={{ fontSize: 10 }} />
                        <YAxis domain={[0, 1]} tick={{ fontSize: 10 }} />
                        <Tooltip />
                        <Legend wrapperStyle={{ fontSize: "10px" }} />
                        <Line type="monotone" dataKey="15.1" name={bi("15.1 Hutan & DAS", "15.1 Forests")} stroke="#15803d" strokeWidth={2} dot={{ r: 2.5 }} />
                        <Line type="monotone" dataKey="13.1" name={bi("13.1 Iklim", "13.1 Climate")} stroke="#0f766e" strokeWidth={2} dot={{ r: 2.5 }} />
                        <Line type="monotone" dataKey="11.5" name={bi("11.5 Tahan Banjir", "11.5 Resilience")} stroke="#d97706" strokeWidth={1.8} dot={{ r: 2 }} />
                        <Line type="monotone" dataKey="6.4" name={bi("6.4 Air Bersih", "6.4 Clean Water")} stroke="#0284c7" strokeWidth={1.8} dot={{ r: 2 }} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Plain-Language Glossary of SDG Codes */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-xs font-bold text-[#0b3b3c] flex items-center gap-1.5">
            <BookOpen className="h-3.5 w-3.5 text-[#0f766e]" />
            {bi("Kamus Singkat Arti Kode Target SDGs (1.1, 2.1, 6.4, 11.5, 13.1, 15.1)", "Plain-Language Guide to SDG Target Codes")}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {MATRIX_TARGETS.map((t) => (
              <div
                key={t.code}
                onClick={() => setSelectedGoalId(t.sdgNumber)}
                className="rounded-xl border border-[var(--pm-border)] bg-[#f7fbfa] hover:border-[#0f766e] p-2.5 text-xs cursor-pointer transition"
              >
                <div className="flex items-center gap-2 mb-1">
                  <span
                    className="inline-block rounded-md px-1.5 py-0.5 text-[10px] font-extrabold text-white"
                    style={{ backgroundColor: t.color }}
                  >
                    SDG {t.code}
                  </span>
                  <span className="font-bold text-[#0b3b3c]">
                    {lang === "id" ? t.fullId : t.fullEn}
                  </span>
                </div>
                <p className="text-[11px] text-[#5b7876]">
                  {lang === "id" ? t.plainId : t.plainEn}
                </p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
