import React, { useEffect, useMemo, useState } from "react";
import { ArrowLeft, Award, ChevronRight, GitBranch, Info, Layers, RotateCcw, X, ZoomIn, ZoomOut } from "lucide-react";
import { Badge } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { useTranslation } from "@/lib/i18n";

export type CldDomain = "economic" | "environment" | "health_social" | "governance";

export interface CldNode {
  id: string;
  label: string;
  labelEn?: string;
  domain: CldDomain;
  x: number;
  y: number;
  description: string;
  descriptionEn?: string;
  subTheme?: string;
}

export interface CldEdge {
  id: string;
  source: string;
  target: string;
  polarity: "+" | "-";
  delayed?: boolean;
  curve?: number;
  color?: string;
}

export interface CldLoop {
  id: string;
  type: "R" | "B";
  name: string;
  nameEn?: string;
  x: number;
  y: number;
  summary: string;
  summaryEn?: string;
}

interface CldNetwork {
  id: string;
  title: string;
  titleEn: string;
  subtitle: string;
  nodes: CldNode[];
  edges: CldEdge[];
  loops: CldLoop[];
}

interface CausalLoopDiagramProps {
  topic?: string;
  problemText?: string;
  isDemoData?: boolean;
}

const DOMAIN_META: Record<
  CldDomain,
  { idLabel: string; enLabel: string; fill: string; stroke: string; badgeBg: string; text: string }
> = {
  economic: {
    idLabel: "Ekonomi & Mata Pencaharian",
    enLabel: "Economic & Livelihoods",
    fill: "rgba(34, 197, 94, 0.12)",
    stroke: "#15803d",
    badgeBg: "#dcfce7",
    text: "#14532d",
  },
  environment: {
    idLabel: "Lingkungan, Iklim & Ekosistem",
    enLabel: "Environment, Climate & Ecosystem",
    fill: "rgba(245, 158, 11, 0.13)",
    stroke: "#b45309",
    badgeBg: "#fef3c7",
    text: "#78350f",
  },
  health_social: {
    idLabel: "Kesehatan & Kerentanan Sosial",
    enLabel: "Health & Social Vulnerability",
    fill: "rgba(168, 85, 247, 0.12)",
    stroke: "#7e22ce",
    badgeBg: "#f3e8ff",
    text: "#581c87",
  },
  governance: {
    idLabel: "Tata Kelola, Kebijakan & Intervensi",
    enLabel: "Governance, Policy & Interventions",
    fill: "rgba(59, 130, 246, 0.12)",
    stroke: "#1d4ed8",
    badgeBg: "#dbeafe",
    text: "#1e3a8a",
  },
};

function buildRootNetwork(topic: string, problemText: string): CldNetwork {
  const combined = `${topic} ${problemText}`.toLowerCase();

  // 1. RENEWABLE ENERGY / SOLAR / PLTS SCENARIO
  if (/(surya|solar|energi|listrik|renewable|plts)/.test(combined)) {
    return {
      id: "root-solar",
      title: "Peta Sistem: Transisi Energi Surya & Elektrifikasi Desa",
      titleEn: "System Map: Rural Solar Energy Transition",
      subtitle: "18 faktor lintas 4 domain • Klik faktor mana saja untuk membuka jaringan sub-isu baru",
      nodes: [
        // Economic
        { id: "s1", label: "Produktivitas UMKM Desa", labelEn: "Village MSME Productivity", domain: "economic", x: 155, y: 95, description: "Jam kerja produktif dan kapasitas pendingin/mesin usaha warga." },
        { id: "s2", label: "Pendapatan Rumah Tangga", labelEn: "Household Income", domain: "economic", x: 365, y: 75, description: "Daya beli keluarga dan kemampuan membayar iuran listrik desa." },
        { id: "s3", label: "Biaya BBM & Genset Diesel", labelEn: "Diesel & Fuel Costs", domain: "economic", x: 165, y: 205, description: "Pengeluaran tinggi warga untuk bahan bakar genset yang fluktuatif." },
        { id: "s4", label: "Kapasitas Kas BUMDes", labelEn: "BUMDes Cash Reserve", domain: "economic", x: 405, y: 185, description: "Dana cadangan desa untuk perawatan inverter dan penggantian baterai." },
        { id: "s5", label: "Ketimpangan Tarif Iuran", labelEn: "Tariff Affordability Gap", domain: "economic", x: 560, y: 110, description: "Keluarga miskin kesulitan membayar iuran flat pemeliharaan PLTS." },
        // Environment
        { id: "s6", label: "Kapasitas Daya PLTS", labelEn: "Solar PV Capacity", domain: "environment", x: 750, y: 115, description: "Pasokan energi surya terpasang dan efisiensi panel terhadap debu/cuaca." },
        { id: "s7", label: "Emisi Karbon & Polusi", labelEn: "Carbon & Diesel Pollution", domain: "environment", x: 965, y: 105, description: "Emisi CO2 dan asap genset diesel di permukiman." },
        { id: "s8", label: "Degradasi Baterai Lithium", labelEn: "Battery Degradation", domain: "environment", x: 945, y: 225, description: "Penurunan daya simpan baterai setelah 3-5 tahun pemakaian." },
        { id: "s9", label: "Limbah Elektronik (E-Waste)", labelEn: "Solar E-Waste & B3", domain: "environment", x: 775, y: 255, description: "Risiko pencemaran logam berat dari baterai dan inverter bekas." },
        { id: "s10", label: "Pencemaran Air Tanah", labelEn: "Groundwater Contamination", domain: "environment", x: 955, y: 345, description: "Risiko kebocoran asam/timbal ke sumur warga bila e-waste dibuang sembarangan." },
        // Health & Social
        { id: "s11", label: "Layanan Posyandu & Sekolah", labelEn: "Clinic & School Services", domain: "health_social", x: 165, y: 375, description: "Ketersediaan rantai dingin vaksin dan penerangan belajar malam." },
        { id: "s12", label: "Kesehatan & Kualitas Belajar", labelEn: "Health & Learning Quality", domain: "health_social", x: 155, y: 505, description: "Penurunan ISPA dari asap genset dan peningkatan jam belajar anak." },
        { id: "s13", label: "Keterampilan Teknisi Lokal", labelEn: "Local Technician Skills", domain: "health_social", x: 385, y: 405, description: "Ketersediaan pemuda desa terlatih untuk merawat panel dan inverter." },
        { id: "s14", label: "Konflik Sosial Pengelolaan", labelEn: "Community Governance Friction", domain: "health_social", x: 375, y: 535, description: "Ketidakpercayaan warga jika transparansi kas dan tarif tidak jelas." },
        // Governance
        { id: "s15", label: "Program PLTS & Subsidi Hijau", labelEn: "Solar Program & Subsidies", domain: "governance", x: 600, y: 375, description: "Intervensi pengadaan PLTS komunal dan skema subsidi silang." },
        { id: "s16", label: "Skema Buy-Back Baterai B3", labelEn: "Battery Buy-Back Policy", domain: "governance", x: 795, y: 425, description: "Kontrak wajib penarikan kembali baterai bekas oleh vendor resmi." },
        { id: "s17", label: "Pelatihan Teknisi & SOP", labelEn: "Technician Training & SOP", domain: "governance", x: 615, y: 525, description: "Kurikulum pemeliharaan rutin mingguan dan audit kas BUMDes." },
        { id: "s18", label: "Kepercayaan & Kepatuhan Warga", labelEn: "Public Trust & Compliance", domain: "governance", x: 890, y: 525, description: "Kesediaan warga menjaga aset bersama dan menyetor e-waste." },
      ],
      edges: [
        { id: "se1", source: "s6", target: "s1", polarity: "+", curve: -28, color: "#15803d" },
        { id: "se2", source: "s1", target: "s2", polarity: "+", curve: -20, color: "#15803d" },
        { id: "se3", source: "s2", target: "s4", polarity: "+", curve: 18, color: "#15803d" },
        { id: "se4", source: "s4", target: "s6", polarity: "+", curve: -22, color: "#15803d" },
        { id: "se5", source: "s6", target: "s3", polarity: "-", curve: 26, color: "#15803d" },
        { id: "se6", source: "s3", target: "s2", polarity: "-", curve: -18, color: "#dc2626" },
        { id: "se7", source: "s6", target: "s7", polarity: "-", curve: -18, color: "#b45309" },
        { id: "se8", source: "s6", target: "s8", polarity: "+", curve: 20, color: "#b45309", delayed: true },
        { id: "se9", source: "s8", target: "s9", polarity: "+", curve: 18, color: "#dc2626", delayed: true },
        { id: "se10", source: "s9", target: "s10", polarity: "+", curve: 20, color: "#dc2626" },
        { id: "se11", source: "s10", target: "s12", polarity: "-", curve: 35, color: "#7e22ce" },
        { id: "se12", source: "s6", target: "s11", polarity: "+", curve: 25, color: "#7e22ce" },
        { id: "se13", source: "s11", target: "s12", polarity: "+", curve: -18, color: "#7e22ce" },
        { id: "se14", source: "s5", target: "s14", polarity: "+", curve: 24, color: "#7e22ce" },
        { id: "se15", source: "s14", target: "s18", polarity: "-", curve: 22, color: "#7e22ce" },
        { id: "se16", source: "s15", target: "s6", polarity: "+", curve: -22, color: "#1d4ed8" },
        { id: "se17", source: "s15", target: "s5", polarity: "-", curve: -20, color: "#1d4ed8" },
        { id: "se18", source: "s15", target: "s16", polarity: "+", curve: 18, color: "#1d4ed8" },
        { id: "se19", source: "s16", target: "s9", polarity: "-", curve: -18, color: "#1d4ed8", delayed: true },
        { id: "se20", source: "s15", target: "s17", polarity: "+", curve: -18, color: "#1d4ed8" },
        { id: "se21", source: "s17", target: "s13", polarity: "+", curve: 18, color: "#1d4ed8" },
        { id: "se22", source: "s13", target: "s6", polarity: "+", curve: -25, color: "#1d4ed8" },
        { id: "se23", source: "s18", target: "s4", polarity: "+", curve: -22, color: "#1d4ed8" },
      ],
      loops: [
        { id: "R1", type: "R", name: "Penguat Ekonomi Energi Bersih", nameEn: "Clean Energy Prosperity Loop", x: 270, y: 140, summary: "PLTS naik → produktivitas UMKM & pendapatan naik → kas BUMDes kuat → daya PLTS terjaga." },
        { id: "R2", type: "R", name: "Risiko Limbah Elektronik (Jeda 3-5 Thn)", nameEn: "Delayed E-Waste Risk Loop", x: 860, y: 185, summary: "Ekspansi PLTS tanpa daur ulang memicu degradasi baterai → limbah B3 → pencemaran air." },
        { id: "B1", type: "B", name: "Penyeimbang Buy-Back E-Waste", nameEn: "Balancing E-Waste Buy-Back", x: 705, y: 340, summary: "Kebijakan buy-back baterai & kepatuhan warga menekan penumpukan limbah elektronik." },
        { id: "B2", type: "B", name: "Penyeimbang Teknisi Lokal", nameEn: "Balancing Local Maintenance", x: 500, y: 455, summary: "Pelatihan teknisi desa mencegah panel mangkrak dan menjaga keandalan listrik." },
      ],
    };
  }

  // 2. FOOD SECURITY / AGRICULTURE / STUNTING SCENARIO
  if (/(pangan|panen|tani|kekeringan|stunting|gizi|beras|food|rice|crop)/.test(combined)) {
    return {
      id: "root-food",
      title: "Peta Sistem: Gagal Panen, Ketahanan Pangan & Stunting Desa",
      titleEn: "System Map: Crop Failure, Food Security & Stunting",
      subtitle: "18 faktor lintas 4 domain • Klik faktor mana saja untuk membuka jaringan sub-isu baru",
      nodes: [
        // Economic
        { id: "f1", label: "Produktivitas Panen Petani", labelEn: "Smallholder Crop Yield", domain: "economic", x: 165, y: 95, description: "Tonase panen padi/palawija per hektar di desa dampingan." },
        { id: "f2", label: "Pendapatan Petani Kecil", labelEn: "Smallholder Income", domain: "economic", x: 375, y: 75, description: "Keuntungan bersih keluarga tani setelah biaya pupuk dan utang." },
        { id: "f3", label: "Jeratan Tengkulak & Utang", labelEn: "Middleman Debt Trap", domain: "economic", x: 175, y: 205, description: "Petani terpaksa menjual gabah murah saat panen untuk bayar pinjaman." },
        { id: "f4", label: "Harga Pangan Lokal", labelEn: "Local Food Prices", domain: "economic", x: 400, y: 185, description: "Volatilitas harga beras dan protein saat gagal panen." },
        { id: "f5", label: "Ketergantungan Pupuk Kimia", labelEn: "Chemical Fertilizer Reliance", domain: "economic", x: 565, y: 110, description: "Biaya input tinggi yang menurunkan kesuburan biologis tanah." },
        // Environment
        { id: "f6", label: "Pergeseran Pola Hujan", labelEn: "Erratic Rainfall Shift", domain: "environment", x: 765, y: 95, description: "Jeda kering ekstrem di fase tanam dan banjir di fase panen." },
        { id: "f7", label: "Degradasi Kesuburan Tanah", labelEn: "Soil Fertility Degradation", domain: "environment", x: 755, y: 205, description: "Menurunnya bahan organik tanah sehingga lahan mudah kering." },
        { id: "f8", label: "Defisit Air Irigasi Mikro", labelEn: "Micro-Irrigation Deficit", domain: "environment", x: 960, y: 170, description: "Saluran irigasi tersier dangkal dan ketiadaan embung petak sawah." },
        { id: "f9", label: "Risiko Gagal Panen", labelEn: "Crop Failure Risk", domain: "environment", x: 945, y: 295, description: "Kerusakan tanaman akibat kekeringan singkat atau serangan hama." },
        // Health & Social
        { id: "f10", label: "Kerawanan Pangan Keluarga", labelEn: "Household Food Insecurity", domain: "health_social", x: 170, y: 365, description: "Penurunan frekuensi dan keragaman makanan bergizi di rumah tangga." },
        { id: "f11", label: "Asupan Protein Ibu & Balita", labelEn: "Maternal & Child Protein", domain: "health_social", x: 375, y: 385, description: "Pola makan balita didominasi karbohidrat sederhana tanpa protein harian." },
        { id: "f12", label: "Prevalensi Stunting Balita", labelEn: "Child Stunting Prevalence", domain: "health_social", x: 175, y: 505, description: "Gangguan tumbuh kembang anak akibat kurang gizi kronis & sanitasi." },
        { id: "f13", label: "Sanitasi & Air Bersih Desa", labelEn: "Village Water & Sanitation", domain: "health_social", x: 390, y: 525, description: "Akses air minum aman yang mencegah diare berulang pada balita." },
        // Governance
        { id: "f14", label: "Pertanian Regeneratif & Kompos", labelEn: "Regenerative Farming", domain: "governance", x: 615, y: 350, description: "Sekolah lapang pemulihan tanah, benih tahan kering, & kompos lokal." },
        { id: "f15", label: "Embung Mikro & Irigasi Tetes", labelEn: "Micro-Ponds & Drip Irrigation", domain: "governance", x: 825, y: 405, description: "Penampungan air hujan skala kelompok tani." },
        { id: "f16", label: "Lumbung Pangan & Koperasi", labelEn: "Village Food Bank & Coop", domain: "governance", x: 605, y: 485, description: "Cadangan pangan desa dan pembiayaan mikro bebas tengkulak." },
        { id: "f17", label: "Dapur Gizi Posyandu & Bansos", labelEn: "Posyandu Nutrition Program", domain: "governance", x: 845, y: 525, description: "Integrasi hasil kebun pangan desa dengan PMT balita rentan." },
        { id: "f18", label: "Asuransi & Dana Transisi", labelEn: "Transition Crop Insurance", domain: "governance", x: 970, y: 440, description: "Penyangga pendapatan petani saat tahun ke-1 transisi organik." },
      ],
      edges: [
        { id: "fe1", source: "f1", target: "f2", polarity: "+", curve: -18, color: "#15803d" },
        { id: "fe2", source: "f2", target: "f3", polarity: "-", curve: 20, color: "#15803d" },
        { id: "fe3", source: "f3", target: "f2", polarity: "-", curve: 20, color: "#dc2626" },
        { id: "fe4", source: "f1", target: "f4", polarity: "-", curve: 22, color: "#15803d" },
        { id: "fe5", source: "f5", target: "f7", polarity: "+", curve: -18, color: "#b45309", delayed: true },
        { id: "fe6", source: "f6", target: "f8", polarity: "+", curve: -18, color: "#b45309" },
        { id: "fe7", source: "f7", target: "f9", polarity: "+", curve: 18, color: "#dc2626" },
        { id: "fe8", source: "f8", target: "f9", polarity: "+", curve: 18, color: "#dc2626" },
        { id: "fe9", source: "f9", target: "f1", polarity: "-", curve: -35, color: "#dc2626" },
        { id: "fe10", source: "f4", target: "f10", polarity: "+", curve: -22, color: "#7e22ce" },
        { id: "fe11", source: "f10", target: "f11", polarity: "-", curve: 18, color: "#7e22ce" },
        { id: "fe12", source: "f11", target: "f12", polarity: "-", curve: 20, color: "#7e22ce", delayed: true },
        { id: "fe13", source: "f13", target: "f12", polarity: "-", curve: 18, color: "#7e22ce" },
        { id: "fe14", source: "f14", target: "f7", polarity: "-", curve: -20, color: "#1d4ed8", delayed: true },
        { id: "fe15", source: "f14", target: "f5", polarity: "-", curve: -22, color: "#1d4ed8" },
        { id: "fe16", source: "f15", target: "f8", polarity: "-", curve: 22, color: "#1d4ed8" },
        { id: "fe17", source: "f16", target: "f3", polarity: "-", curve: -28, color: "#1d4ed8" },
        { id: "fe18", source: "f16", target: "f10", polarity: "-", curve: -18, color: "#1d4ed8" },
        { id: "fe19", source: "f17", target: "f11", polarity: "+", curve: 24, color: "#1d4ed8" },
        { id: "fe20", source: "f18", target: "f2", polarity: "+", curve: -32, color: "#1d4ed8" },
      ],
      loops: [
        { id: "R1", type: "R", name: "Lingkaran Utang & Gagal Panen", nameEn: "Debt & Crop Loss Loop", x: 280, y: 145, summary: "Panen turun → pendapatan turun → jeratan tengkulak naik → petani tak mampu beli benih unggul." },
        { id: "R2", type: "R", name: "Lingkaran Degradasi Tanah", nameEn: "Soil Degradation Loop", x: 750, y: 150, summary: "Pupuk kimia berlebih merusak mikroba tanah → tanah mudah kering → gagal panen makin sering." },
        { id: "R3", type: "R", name: "Lingkaran Kemiskinan & Stunting", nameEn: "Food Insecurity & Stunting Loop", x: 270, y: 445, summary: "Harga pangan naik → asupan protein balita turun → stunting meningkat → kerentanan jangka panjang." },
        { id: "B1", type: "B", name: "Penyeimbang Pertanian Regeneratif", nameEn: "Balancing Regenerative Farming", x: 705, y: 290, summary: "Kompos lokal + embung mikro memulihkan kesuburan tanah dan menekan risiko gagal panen (dengan jeda)." },
        { id: "B2", type: "B", name: "Penyeimbang Lumbung & Posyandu", nameEn: "Balancing Food Bank & Nutrition", x: 520, y: 440, summary: "Lumbung pangan desa memutus tengkulak dan memasok dapur gizi posyandu." },
      ],
    };
  }

  // 3. DEFAULT COMPLEX WATERSHED / FLOOD / WASTE / POVERTY ECOSYSTEM (18 nodes, 24 edges, 5 loops)
  const customTitle = topic && topic.trim().length > 3 ? topic : "Banjir Berulang, Degradasi DAS, Sampah & Kerentanan Sosial";
  return {
    id: "root-watershed",
    title: `Peta Sistem: ${customTitle}`,
    titleEn: `System Map: ${customTitle}`,
    subtitle: "18 faktor lintas 4 domain • Klik faktor mana saja untuk membuka jaringan sub-isu baru",
    nodes: [
      // Economic (Top-Left Green)
      { id: "n1", label: "Aktivitas Ekonomi & UMKM", labelEn: "Local MSME Activity", domain: "economic", x: 150, y: 95, description: "Produktivitas UMKM, pasar rakyat, dan pekerja informal harian." },
      { id: "n2", label: "Pendapatan Rumah Tangga", labelEn: "Household Income", domain: "economic", x: 365, y: 75, description: "Daya beli dan tabungan darurat keluarga di wilayah rawan." },
      { id: "n3", label: "Kerusakan Aset & Panen", labelEn: "Asset & Crop Damage", domain: "economic", x: 225, y: 195, description: "Kerugian sawah, rumah, dan stok dagangan setiap kali genangan terjadi." },
      { id: "n4", label: "Tekanan Alih Fungsi Lahan", labelEn: "Land Conversion Pressure", domain: "economic", x: 475, y: 150, description: "Pembukaan lereng hulu untuk tanaman semusim & permukiman demi uang cepat." },
      { id: "n5", label: "Mata Pencaharian Alternatif", labelEn: "Alternative Green Livelihoods", domain: "economic", x: 560, y: 75, description: "Akses agroforestri, kopi konservasi, dan insentif jasa lingkungan (PES)." },

      // Environment (Top-Right Amber)
      { id: "n6", label: "Deforestasi & Tutupan Hulu", labelEn: "Upstream Deforestation", domain: "environment", x: 755, y: 110, description: "Hilangnya vegetasi penahan air hujan di daerah tangkapan air hulu." },
      { id: "n7", label: "Erosi & Sedimentasi Sungai", labelEn: "River Erosion & Siltation", domain: "environment", x: 965, y: 150, description: "Lumpur dari lereng curam mendangkalkan badan sungai utama." },
      { id: "n8", label: "Curah Hujan Ekstrem", labelEn: "Extreme Rainfall Events", domain: "environment", x: 960, y: 265, description: "Intensitas hujan tinggi akibat variabilitas perubahan iklim." },
      { id: "n9", label: "Limpasan Air & Banjir", labelEn: "Surface Runoff & Flooding", domain: "environment", x: 725, y: 245, description: "Frekuensi, tinggi, dan durasi genangan banjir di wilayah hilir." },
      { id: "n10", label: "Sumbatan Sampah Drainase", labelEn: "Drainage Waste Clogging", domain: "environment", x: 830, y: 350, description: "Sampah plastik dan popok menyumbat pintu air dan saluran sekunder." },

      // Health & Social (Bottom-Left Purple)
      { id: "n11", label: "Kerentanan Populasi", labelEn: "Population Vulnerability", domain: "health_social", x: 185, y: 355, description: "Paparan keluarga miskin, lansia, dan anak di bantaran sungai." },
      { id: "n12", label: "Risiko Penyakit & Sanitasi", labelEn: "Waterborne Disease Risk", domain: "health_social", x: 145, y: 495, description: "Pencemaran sumur warga memicu diare, leptospirosis, dan infeksi kulit." },
      { id: "n13", label: "Biaya Berobat & Putus Sekolah", labelEn: "Health Cost & School Disruption", domain: "health_social", x: 355, y: 540, description: "Pengeluaran darurat kesehatan dan terganggunya akses sekolah saat banjir." },
      { id: "n14", label: "Kapasitas Adaptasi Warga", labelEn: "Community Coping Capacity", domain: "health_social", x: 370, y: 415, description: "Kesiapsiagaan RW, posko siaga, dan gotong royong evakuasi." },

      // Governance & Interventions (Bottom-Right Blue)
      { id: "n15", label: "Intervensi Terpadu Hulu-Hilir", labelEn: "Integrated Watershed Policy", domain: "governance", x: 590, y: 370, description: "Paket restorasi agroforestri, normalisasi drainase, & tata ruang." },
      { id: "n16", label: "Bank Sampah & TPS3R Warga", labelEn: "Community Waste Bank", domain: "governance", x: 790, y: 455, description: "Pemilahan sampah tingkat RW + jadwal angkut residu rutin." },
      { id: "n17", label: "Kepercayaan & Partisipasi", labelEn: "Public Trust & Participation", domain: "governance", x: 605, y: 515, description: "Keterlibatan aktif warga dalam menjaga sungai dan mematuhi sempadan." },
      { id: "n18", label: "Peringatan Dini & Pompa", labelEn: "Early Warning & Drainage", domain: "governance", x: 965, y: 465, description: "Sensor tinggi muka air hulu dan normalisasi saluran berkala." },
    ],
    edges: [
      { id: "e1", source: "n1", target: "n2", polarity: "+", curve: -20, color: "#15803d" },
      { id: "e2", source: "n2", target: "n4", polarity: "-", curve: -18, color: "#15803d" },
      { id: "e3", source: "n5", target: "n4", polarity: "-", curve: -18, color: "#15803d" },
      { id: "e4", source: "n4", target: "n6", polarity: "+", curve: -20, color: "#b45309" },
      { id: "e5", source: "n6", target: "n7", polarity: "+", curve: -18, color: "#b45309", delayed: true },
      { id: "e6", source: "n7", target: "n9", polarity: "+", curve: 18, color: "#b45309" },
      { id: "e7", source: "n8", target: "n9", polarity: "+", curve: 16, color: "#b45309" },
      { id: "e8", source: "n10", target: "n9", polarity: "+", curve: -18, color: "#dc2626" },
      { id: "e9", source: "n9", target: "n3", polarity: "+", curve: -26, color: "#dc2626" },
      { id: "e10", source: "n3", target: "n1", polarity: "-", curve: -20, color: "#15803d" },
      { id: "e11", source: "n9", target: "n11", polarity: "+", curve: 26, color: "#7e22ce" },
      { id: "e12", source: "n11", target: "n12", polarity: "+", curve: -18, color: "#7e22ce" },
      { id: "e13", source: "n12", target: "n13", polarity: "+", curve: 18, color: "#7e22ce" },
      { id: "e14", source: "n13", target: "n2", polarity: "-", curve: -36, color: "#7e22ce" },
      { id: "e15", source: "n12", target: "n14", polarity: "-", curve: 16, color: "#7e22ce" },
      { id: "e16", source: "n14", target: "n11", polarity: "-", curve: 18, color: "#7e22ce" },
      { id: "e17", source: "n14", target: "n15", polarity: "+", curve: 16, color: "#1d4ed8" },
      { id: "e18", source: "n15", target: "n5", polarity: "+", curve: -28, color: "#1d4ed8", delayed: true },
      { id: "e19", source: "n15", target: "n6", polarity: "-", curve: -24, color: "#1d4ed8", delayed: true },
      { id: "e20", source: "n15", target: "n16", polarity: "+", curve: 18, color: "#1d4ed8" },
      { id: "e21", source: "n16", target: "n10", polarity: "-", curve: -18, color: "#1d4ed8", delayed: true },
      { id: "e22", source: "n15", target: "n17", polarity: "+", curve: -18, color: "#1d4ed8" },
      { id: "e23", source: "n17", target: "n16", polarity: "+", curve: 18, color: "#1d4ed8" },
      { id: "e24", source: "n15", target: "n18", polarity: "+", curve: 22, color: "#1d4ed8" },
      { id: "e25", source: "n18", target: "n9", polarity: "-", curve: 26, color: "#1d4ed8" },
    ],
    loops: [
      { id: "R1", type: "R", name: "Penguat Kerugian & Alih Fungsi Lahan", nameEn: "Loss & Land Conversion Loop", x: 355, y: 175, summary: "Banjir merusak aset → pendapatan turun → tekanan alih fungsi lahan hulu naik → banjir makin parah." },
      { id: "R2", type: "R", name: "Penguat Kerentanan Kesehatan", nameEn: "Health Vulnerability Loop", x: 265, y: 455, summary: "Kerentanan naik → penyakit pasca-banjir naik → kapasitas adaptasi turun → kerentanan makin dalam." },
      { id: "R3", type: "R", name: "Jebakan Biaya Berobat & Kemiskinan", nameEn: "Medical Cost Poverty Trap", x: 455, y: 300, summary: "Penyakit memicu biaya berobat darurat → tabungan keluarga habis → makin rentan saat banjir berikutnya." },
      { id: "B1", type: "B", name: "Penyeimbang Restorasi DAS & PES", nameEn: "Balancing Watershed & PES", x: 650, y: 180, summary: "Intervensi agroforestri berinsentif menekan deforestasi hulu dan sedimentasi (jeda 2-3 tahun)." },
      { id: "B2", type: "B", name: "Penyeimbang Bank Sampah & Partisipasi", nameEn: "Balancing Waste Bank Loop", x: 705, y: 430, summary: "Kepercayaan warga memperkuat bank sampah RW → sumbatan drainase turun → durasi banjir berkurang." },
    ],
  };
}

/**
 * Dynamically spawns a brand-new, detailed sub-network CLD whenever the user clicks
 * "Buka Jaringan Detail" (or double-clicks) on ANY node at any depth!
 */
function buildDrilldownSubNetwork(node: CldNode, depth: number): CldNetwork {
  const lbl = node.label;
  const lvLabel = depth === 1 ? "Sub-Jaringan Struktural (Level 2)" : `Jaringan Mikro / Grassroots (Level ${depth + 1})`;
  const lower = lbl.toLowerCase();

  // Tailored rich sub-networks for key themes, plus smart dynamic generator for ANY node
  if (/(alih fungsi|deforestasi|hulu|tanah|erosi)/.test(lower)) {
    return {
      id: `sub-${node.id}-${depth}`,
      title: `${lvLabel}: ${lbl}`,
      titleEn: `Sub-Network: ${node.labelEn || lbl}`,
      subtitle: "Membedah akar ekonomi petani hulu, teknik konservasi petak lahan, & risiko masa tunggu",
      nodes: [
        { id: `${node.id}-c`, label: lbl, domain: node.domain, x: 560, y: 280, description: node.description },
        { id: `${node.id}-1`, label: "Kebutuhan Uang Tunai Harian", domain: "economic", x: 185, y: 120, description: "Petani lahan miring butuh pemasukan mingguan dari sayuran semusim." },
        { id: `${node.id}-2`, label: "Masa Tunggu Pohon 2-3 Tahun", domain: "economic", x: 425, y: 105, description: "Ketiadaan penghasilan selama pohon agroforestri belum berbuah." },
        { id: `${node.id}-3`, label: "Ketiadaan Terasering Kebun", domain: "environment", x: 825, y: 125, description: "Petak kebun curam tanpa parit penahan limpasan hujan." },
        { id: `${node.id}-4`, label: "Hanyutnya Lapisan Tanah Atas", domain: "environment", x: 945, y: 270, description: "Topsoil subur tergerus ke sungai, menurunkan produktivitas kebun." },
        { id: `${node.id}-5`, label: "Ketidakpastian Status Lahan", domain: "health_social", x: 205, y: 455, description: "Petani penggarap enggan menanam pohon jangka panjang tanpa kepastian izin." },
        { id: `${node.id}-6`, label: "Akses Pasar Kopi/Buah Konservasi", domain: "economic", x: 430, y: 485, description: "Jaminan pembeli (off-taker) komoditas agroforestri ramah sungai." },
        { id: `${node.id}-7`, label: "Skema Tumpang Sari + Insentif PES", domain: "governance", x: 755, y: 470, description: "Pembayaran jasa lingkungan dari hilir + tanaman sela bernilai cepat." },
        { id: `${node.id}-8`, label: "Pendampingan Kelompok Tani Hulu", domain: "governance", x: 940, y: 415, description: "Pelatihan rorak, terasering bambu, dan koperasi tani hulu." },
      ],
      edges: [
        { id: "se1", source: `${node.id}-1`, target: `${node.id}-c`, polarity: "+", curve: 20, color: "#15803d" },
        { id: "se2", source: `${node.id}-2`, target: `${node.id}-1`, polarity: "+", curve: -18, color: "#dc2626" },
        { id: "se3", source: `${node.id}-c`, target: `${node.id}-3`, polarity: "+", curve: -18, color: "#b45309" },
        { id: "se4", source: `${node.id}-3`, target: `${node.id}-4`, polarity: "+", curve: 18, color: "#dc2626" },
        { id: "se5", source: `${node.id}-4`, target: `${node.id}-1`, polarity: "+", curve: -40, color: "#dc2626", delayed: true },
        { id: "se6", source: `${node.id}-5`, target: `${node.id}-c`, polarity: "+", curve: 20, color: "#7e22ce" },
        { id: "se7", source: `${node.id}-7`, target: `${node.id}-2`, polarity: "-", curve: -26, color: "#1d4ed8" },
        { id: "se8", source: `${node.id}-7`, target: `${node.id}-6`, polarity: "+", curve: 18, color: "#1d4ed8" },
        { id: "se9", source: `${node.id}-6`, target: `${node.id}-c`, polarity: "-", curve: 18, color: "#15803d", delayed: true },
        { id: "se10", source: `${node.id}-8`, target: `${node.id}-3`, polarity: "-", curve: 20, color: "#1d4ed8" },
      ],
      loops: [
        { id: "R-SUB1", type: "R", name: "Lingkaran Erosi & Kemiskinan Hulu", x: 565, y: 155, summary: "Tanah hanyut → kebun makin tidak subur → petani memperluas bukaan lahan baru." },
        { id: "B-SUB1", type: "B", name: "Penyeimbang Insentif PES & Tumpang Sari", x: 645, y: 390, summary: "Insentif jasa lingkungan menutup masa tunggu 2-3 tahun hingga agroforestri panen." },
      ],
    };
  }

  if (/(sampah|drainase|bank sampah|e-waste|limbah)/.test(lower)) {
    return {
      id: `sub-${node.id}-${depth}`,
      title: `${lvLabel}: ${lbl}`,
      titleEn: `Sub-Network: ${node.labelEn || lbl}`,
      subtitle: "Membedah perilaku rumah tangga tingkat RT/RW, rantai angkut residu, & mitigasi limbah",
      nodes: [
        { id: `${node.id}-c`, label: lbl, domain: node.domain, x: 560, y: 280, description: node.description },
        { id: `${node.id}-1`, label: "60% Rumah Tanpa Angkutan Rutin", domain: "governance", x: 200, y: 130, description: "Gang sempit bantaran tidak terjangkau truk sampah dinas." },
        { id: `${node.id}-2`, label: "Pembuangan Malam ke Anak Sungai", domain: "environment", x: 455, y: 110, description: "Sampah plastik & popok dibuang diam-diam saat malam hari." },
        { id: `${node.id}-3`, label: "Residu Multilayer Tak Laku Jual", domain: "economic", x: 830, y: 130, description: "Bank sampah hanya menyerap botol PET; saset/popok tetap menumpuk." },
        { id: `${node.id}-4`, label: "Pintu Air & Gorong-Gorong Mampet", domain: "environment", x: 935, y: 285, description: "Aliran hujan tertahan sehingga genangan naik cepat." },
        { id: `${node.id}-5`, label: "Insentif Tabungan Kompos Warga", domain: "economic", x: 215, y: 465, description: "Tukar sampah terpilah dengan sembako/kompos kebun pangan." },
        { id: `${node.id}-6`, label: "Gerobak Motor & Jadwal RW", domain: "governance", x: 550, y: 485, description: "Armada pengangkut mikro yang masuk hingga gang sempit." },
        { id: `${node.id}-7`, label: "Kemitraan TPS3R & Daur Ulang", domain: "governance", x: 865, y: 455, description: "Pengolahan residu terintegrasi agar tidak menumpuk di bank sampah." },
      ],
      edges: [
        { id: "we1", source: `${node.id}-1`, target: `${node.id}-2`, polarity: "+", curve: -18, color: "#dc2626" },
        { id: "we2", source: `${node.id}-2`, target: `${node.id}-c`, polarity: "+", curve: 18, color: "#dc2626" },
        { id: "we3", source: `${node.id}-3`, target: `${node.id}-c`, polarity: "+", curve: -18, color: "#b45309" },
        { id: `${node.id}-e4`, source: `${node.id}-c`, target: `${node.id}-4`, polarity: "+", curve: 18, color: "#dc2626" },
        { id: "we5", source: `${node.id}-5`, target: `${node.id}-2`, polarity: "-", curve: -24, color: "#15803d" },
        { id: "we6", source: `${node.id}-6`, target: `${node.id}-1`, polarity: "-", curve: -22, color: "#1d4ed8" },
        { id: "we7", source: `${node.id}-7`, target: `${node.id}-3`, polarity: "-", curve: 22, color: "#1d4ed8", delayed: true },
        { id: "we8", source: `${node.id}-6`, target: `${node.id}-7`, polarity: "+", curve: 18, color: "#1d4ed8" },
      ],
      loops: [
        { id: "R-W1", type: "R", name: "Lingkaran Buang Sampah ke Sungai", x: 350, y: 200, summary: "Tidak ada angkutan → buang ke sungai → saluran mampet & bau → warga makin apatis." },
        { id: "B-W1", type: "B", name: "Penyeimbang Armada Mikro & TPS3R", x: 705, y: 385, summary: "Gerobak RW + insentif tabungan + TPS3R menyelesaikan sampah bernilai maupun residu." },
      ],
    };
  }

  // Generic dynamic sub-network generator for ANY node clicked at ANY depth!
  return {
    id: `sub-${node.id}-${depth}`,
    title: `${lvLabel}: ${lbl}`,
    titleEn: `Sub-Network: ${node.labelEn || lbl}`,
    subtitle: `Membedah penyebab mikro, dampak lintas sektor, risiko lanjutan, & tuas solusi dari "${lbl}"`,
    nodes: [
      { id: `${node.id}-c`, label: lbl, domain: node.domain, x: 560, y: 275, description: node.description },
      { id: `${node.id}-d1`, label: `Pemicu Ekonomi Mikro (${lbl.slice(0, 14)})`, domain: "economic", x: 195, y: 120, description: `Keterbatasan modal, biaya operasional, atau insentif rumah tangga yang memicu ${lbl}.` },
      { id: `${node.id}-d2`, label: "Hambatan Kapasitas Lapangan", domain: "economic", x: 455, y: 105, description: "Keterbatasan alat, logistik, atau tenaga pelaksana di tingkat desa/kelurahan." },
      { id: `${node.id}-d3`, label: "Tekanan Lingkungan / Eksternal", domain: "environment", x: 830, y: 120, description: "Faktor cuaca, tata ruang, atau kondisi fisik wilayah yang memperberat masalah." },
      { id: `${node.id}-d4`, label: "Dampak Langsung Kelompok Rentan", domain: "health_social", x: 935, y: 295, description: "Beban biaya, kesehatan, atau gangguan aktivitas pada keluarga berpenghasilan rendah." },
      { id: `${node.id}-d5`, label: "Kesenjangan Data & Koordinasi", domain: "governance", x: 205, y: 455, description: "Minimnya pencatatan rutin tingkat RT/RW dan koordinasi lintas lembaga." },
      { id: `${node.id}-d6`, label: "Risiko Dampak Baru (Sekunder)", domain: "environment", x: 515, y: 485, description: `Efek samping yang perlu diantisipasi saat mengintervensi ${lbl} (misal beban biaya transisi atau residu baru).` },
      { id: `${node.id}-d7`, label: "Intervensi Grassroots & Kemitraan", domain: "governance", x: 845, y: 465, description: "Solusi berbasis komunitas, pelatihan kader lokal, dan skema pembiayaan mikro." },
    ],
    edges: [
      { id: "ge1", source: `${node.id}-d1`, target: `${node.id}-c`, polarity: "+", curve: 20, color: "#15803d" },
      { id: "ge2", source: `${node.id}-d2`, target: `${node.id}-c`, polarity: "+", curve: -18, color: "#15803d" },
      { id: "ge3", source: `${node.id}-d3`, target: `${node.id}-c`, polarity: "+", curve: -20, color: "#b45309" },
      { id: "ge4", source: `${node.id}-c`, target: `${node.id}-d4`, polarity: "+", curve: 18, color: "#dc2626" },
      { id: "ge5", source: `${node.id}-d4`, target: `${node.id}-d1`, polarity: "+", curve: -42, color: "#7e22ce", delayed: true },
      { id: "ge6", source: `${node.id}-d5`, target: `${node.id}-d2`, polarity: "+", curve: -20, color: "#1d4ed8" },
      { id: "ge7", source: `${node.id}-d7`, target: `${node.id}-c`, polarity: "-", curve: -18, color: "#1d4ed8", delayed: true },
      { id: "ge8", source: `${node.id}-d7`, target: `${node.id}-d6`, polarity: "+", curve: 18, color: "#b45309", delayed: true },
      { id: "ge9", source: `${node.id}-d7`, target: `${node.id}-d5`, polarity: "-", curve: 24, color: "#1d4ed8" },
    ],
    loops: [
      { id: `R-L${depth}`, type: "R", name: "Lingkaran Penguat Akar Mikro", x: 375, y: 200, summary: `Tekanan ekonomi & hambatan lapangan memperparah ${lbl} dan membebani kelompok rentan.` },
      { id: `B-L${depth}`, type: "B", name: "Penyeimbang Aksi Grassroots", x: 700, y: 385, summary: "Intervensi berbasis komunitas memutus akar masalah sembari memantau risiko efek samping baru." },
    ],
  };
}

interface FundamentalRankEntry {
  node: CldNode;
  rank: 1 | 2 | 3;
  totalConnections: number;
  crossDomains: number;
  score: number;
}

const RANK_STYLE: Record<1 | 2 | 3, { bg: string; border: string; text: string; badgeClass: string }> = {
  1: { bg: "#d97706", border: "#f59e0b", text: "#ffffff", badgeClass: "bg-[#fef3c7] border-[#f59e0b] text-[#92400e]" },
  2: { bg: "#0f766e", border: "#14b8a6", text: "#ffffff", badgeClass: "bg-[#ccfbf1] border-[#14b8a6] text-[#115e59]" },
  3: { bg: "#4f46e5", border: "#6366f1", text: "#ffffff", badgeClass: "bg-[#e0e7ff] border-[#6366f1] text-[#3730a3]" },
};

function computeFundamentalRanks(net: CldNetwork): {
  top3: FundamentalRankEntry[];
  rankMap: Map<string, FundamentalRankEntry>;
} {
  const nodeById = new Map<string, CldNode>();
  net.nodes.forEach((n) => nodeById.set(n.id, n));

  const stats = net.nodes.map((node) => {
    let inDeg = 0;
    let outDeg = 0;
    const neighborDomains = new Set<CldDomain>([node.domain]);
    net.edges.forEach((e) => {
      if (e.source === node.id) {
        outDeg += 1;
        const t = nodeById.get(e.target);
        if (t) neighborDomains.add(t.domain);
      } else if (e.target === node.id) {
        inDeg += 1;
        const s = nodeById.get(e.source);
        if (s) neighborDomains.add(s.domain);
      }
    });
    const totalConnections = inDeg + outDeg;
    const crossDomains = neighborDomains.size;
    // Fundamental leverage score: total hub connections + cross-domain reach + outgoing causal influence
    const score = totalConnections * 2 + crossDomains * 1.5 + outDeg * 0.5;
    return { node, totalConnections, crossDomains, score };
  });

  stats.sort((a, b) => b.score - a.score || b.totalConnections - a.totalConnections);

  const top3: FundamentalRankEntry[] = stats.slice(0, 3).map((item, idx) => ({
    ...item,
    rank: (idx + 1) as 1 | 2 | 3,
  }));
  const rankMap = new Map<string, FundamentalRankEntry>();
  top3.forEach((entry) => rankMap.set(entry.node.id, entry));
  return { top3, rankMap };
}

function computeCurve(x1: number, y1: number, x2: number, y2: number, curve = 24) {
  const mx = (x1 + x2) / 2;
  const my = (y1 + y2) / 2;
  const dx = x2 - x1;
  const dy = y2 - y1;
  const len = Math.hypot(dx, dy) || 1;
  const nx = -dy / len;
  const ny = dx / len;
  const cx = mx + nx * curve;
  const cy = my + ny * curve;

  const endDx = x2 - cx;
  const endDy = y2 - cy;
  const endLen = Math.hypot(endDx, endDy) || 1;
  const tx = x2 - (endDx / endLen) * 32;
  const ty = y2 - (endDy / endLen) * 18;

  const startDx = cx - x1;
  const startDy = cy - y1;
  const startLen = Math.hypot(startDx, startDy) || 1;
  const sx = x1 + (startDx / startLen) * 30;
  const sy = y1 + (startDy / startLen) * 16;

  const t = 0.84;
  const px = (1 - t) * (1 - t) * sx + 2 * (1 - t) * t * cx + t * t * tx;
  const py = (1 - t) * (1 - t) * sy + 2 * (1 - t) * t * cy + t * t * ty;

  const mt = 0.5;
  const dmx = (1 - mt) * (1 - mt) * sx + 2 * (1 - mt) * mt * cx + mt * mt * tx;
  const dmy = (1 - mt) * (1 - mt) * sy + 2 * (1 - mt) * mt * cy + mt * mt * ty;
  const angle = Math.atan2(ty - sy, tx - sx) * (180 / Math.PI);

  return {
    path: `M ${sx} ${sy} Q ${cx} ${cy} ${tx} ${ty}`,
    px: px + nx * 10,
    py: py + ny * 10,
    dmx,
    dmy,
    angle,
  };
}

export const CausalLoopDiagram: React.FC<CausalLoopDiagramProps> = ({
  topic = "",
  problemText = "",
  isDemoData = true,
}) => {
  const { bi, language } = useTranslation();
  const lang = language;

  const rootNetwork = useMemo(() => buildRootNetwork(topic, problemText), [topic, problemText]);

  const [networkStack, setNetworkStack] = useState<CldNetwork[]>([rootNetwork]);
  const [zoom, setZoom] = useState(1);
  const [activeDomain, setActiveDomain] = useState<CldDomain | "all">("all");
  const [selectedNode, setSelectedNode] = useState<CldNode | null>(rootNetwork.nodes[0] ?? null);
  const [selectedLoop, setSelectedLoop] = useState<CldLoop | null>(rootNetwork.loops[0] ?? null);

  // Reset stack whenever the underlying conversation topic/problem changes
  useEffect(() => {
    setNetworkStack([rootNetwork]);
    setSelectedNode(rootNetwork.nodes[0] ?? null);
    setSelectedLoop(rootNetwork.loops[0] ?? null);
    setActiveDomain("all");
    setZoom(1);
  }, [rootNetwork]);

  const currentNetwork = networkStack[networkStack.length - 1] || rootNetwork;
  const isOverlayOpen = networkStack.length > 1;
  const currentRanking = useMemo(() => computeFundamentalRanks(currentNetwork), [currentNetwork]);

  const openSubNetworkForNode = (node: CldNode) => {
    const sub = buildDrilldownSubNetwork(node, networkStack.length);
    setNetworkStack((prev) => [...prev, sub]);
    setSelectedNode(sub.nodes[0] ?? null);
    setSelectedLoop(sub.loops[0] ?? null);
    setActiveDomain("all");
  };

  const jumpToStackIndex = (idx: number) => {
    const sliced = networkStack.slice(0, idx + 1);
    const target = sliced[sliced.length - 1];
    setNetworkStack(sliced);
    setSelectedNode(target.nodes[0] ?? null);
    setSelectedLoop(target.loops[0] ?? null);
    setActiveDomain("all");
  };

  const renderNetworkSvg = (net: CldNetwork, isBackdrop: boolean) => {
    const map = new Map<string, CldNode>();
    net.nodes.forEach((n) => map.set(n.id, n));
    const { rankMap } = computeFundamentalRanks(net);
    const prefix = isBackdrop ? "bg" : "fg";

    const connected = !isBackdrop && selectedNode
      ? (() => {
          const s = new Set<string>([selectedNode.id]);
          net.edges.forEach((e) => {
            if (e.source === selectedNode.id) s.add(e.target);
            if (e.target === selectedNode.id) s.add(e.source);
          });
          return s;
        })()
      : null;

    return (
      <svg viewBox="0 0 1120 600" className="w-full h-auto min-h-[430px] select-none">
        <defs>
          {["#15803d", "#b45309", "#dc2626", "#7e22ce", "#1d4ed8"].map((col) => (
            <marker
              key={col}
              id={`arrow-${prefix}-${col.replace("#", "")}`}
              viewBox="0 0 10 10"
              refX="8"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill={col} />
            </marker>
          ))}
        </defs>

        {/* Organic Domain Background Zones */}
        <path
          d="M 35 40 C 160 10, 520 15, 650 65 C 675 135, 610 230, 440 250 C 230 265, 65 245, 35 155 Z"
          fill={DOMAIN_META.economic.fill}
          opacity={isBackdrop || activeDomain === "all" || activeDomain === "economic" ? 1 : 0.22}
        />
        <text x="55" y="38" fontSize="13.5" fontWeight="700" fill={DOMAIN_META.economic.stroke}>
          {lang === "id" ? DOMAIN_META.economic.idLabel : DOMAIN_META.economic.enLabel}
        </text>

        <path
          d="M 625 60 C 780 35, 1060 55, 1085 185 C 1095 315, 1005 390, 770 390 C 640 390, 595 240, 625 60 Z"
          fill={DOMAIN_META.environment.fill}
          opacity={isBackdrop || activeDomain === "all" || activeDomain === "environment" ? 1 : 0.22}
        />
        <text x="820" y="50" fontSize="13.5" fontWeight="700" fill={DOMAIN_META.environment.stroke}>
          {lang === "id" ? DOMAIN_META.environment.idLabel : DOMAIN_META.environment.enLabel}
        </text>

        <path
          d="M 35 305 C 150 270, 440 280, 485 405 C 510 515, 440 580, 235 580 C 80 580, 25 470, 35 305 Z"
          fill={DOMAIN_META.health_social.fill}
          opacity={isBackdrop || activeDomain === "all" || activeDomain === "health_social" ? 1 : 0.22}
        />
        <text x="55" y="295" fontSize="13.5" fontWeight="700" fill={DOMAIN_META.health_social.stroke}>
          {lang === "id" ? DOMAIN_META.health_social.idLabel : DOMAIN_META.health_social.enLabel}
        </text>

        <path
          d="M 495 330 C 640 305, 1030 355, 1085 465 C 1095 555, 955 585, 675 580 C 510 575, 470 465, 495 330 Z"
          fill={DOMAIN_META.governance.fill}
          opacity={isBackdrop || activeDomain === "all" || activeDomain === "governance" ? 1 : 0.22}
        />
        <text x="805" y="575" fontSize="13.5" fontWeight="700" fill={DOMAIN_META.governance.stroke}>
          {lang === "id" ? DOMAIN_META.governance.idLabel : DOMAIN_META.governance.enLabel}
        </text>

        {/* Curved Causal Edges */}
        {net.edges.map((edge) => {
          const s = map.get(edge.source);
          const t = map.get(edge.target);
          if (!s || !t) return null;
          const domainDim = !isBackdrop && activeDomain !== "all" && s.domain !== activeDomain && t.domain !== activeDomain;
          const selectDim =
            !isBackdrop && selectedNode !== null && edge.source !== selectedNode.id && edge.target !== selectedNode.id;
          const col = edge.color || "#0f766e";
          const g = computeCurve(s.x, s.y, t.x, t.y, edge.curve ?? 22);
          return (
            <g key={edge.id} opacity={domainDim ? 0.14 : selectDim ? 0.38 : 0.96}>
              <path
                d={g.path}
                fill="none"
                stroke={col}
                strokeWidth={selectDim ? "1.5" : "2.1"}
                markerEnd={`url(#arrow-${prefix}-${col.replace("#", "")})`}
              />
              <circle cx={g.px} cy={g.py} r="8" fill="white" opacity="0.92" />
              <text
                x={g.px}
                y={g.py + 3.5}
                textAnchor="middle"
                fontSize="11.5"
                fontWeight="800"
                fill={edge.polarity === "+" ? "#0f766e" : "#dc2626"}
              >
                {edge.polarity}
              </text>
              {edge.delayed && (
                <g transform={`translate(${g.dmx}, ${g.dmy}) rotate(${g.angle})`}>
                  <line x1="-2.5" y1="-6.5" x2="-2.5" y2="6.5" stroke="#0f172a" strokeWidth="2.2" />
                  <line x1="2.5" y1="-6.5" x2="2.5" y2="6.5" stroke="#0f172a" strokeWidth="2.2" />
                </g>
              )}
            </g>
          );
        })}

        {/* Feedback Loop Badges (R / B) */}
        {net.loops.map((loop) => {
          const isSelected = !isBackdrop && selectedLoop?.id === loop.id;
          return (
            <g
              key={loop.id}
              transform={`translate(${loop.x}, ${loop.y})`}
              className={isBackdrop ? "" : "cursor-pointer"}
              onClick={isBackdrop ? undefined : () => setSelectedLoop(loop)}
            >
              <circle
                r="20"
                fill={isSelected ? "#0f766e" : "white"}
                stroke={loop.type === "R" ? "#b45309" : "#0f766e"}
                strokeWidth="2.2"
              />
              <text
                x="0"
                y="4"
                textAnchor="middle"
                fontSize="10.5"
                fontWeight="800"
                fill={isSelected ? "white" : loop.type === "R" ? "#b45309" : "#0f766e"}
              >
                {loop.id} {loop.type === "R" ? "↻" : "↺"}
              </text>
            </g>
          );
        })}

        {/* Interactive Nodes: Single Click Automatically Opens New Sub-Network! */}
        {net.nodes.map((node) => {
          const domainDim = !isBackdrop && activeDomain !== "all" && node.domain !== activeDomain;
          const isSelected = !isBackdrop && selectedNode?.id === node.id;
          const isNeighbor = connected ? connected.has(node.id) : true;
          const meta = DOMAIN_META[node.domain];
          const rankEntry = rankMap.get(node.id);
          const rStyle = rankEntry ? RANK_STYLE[rankEntry.rank] : null;
          const label = lang === "id" ? node.label : node.labelEn || node.label;
          const boxW = Math.min(200, Math.max(146, label.length * 6.8 + 26));
          return (
            <g
              key={node.id}
              transform={`translate(${node.x}, ${node.y})`}
              opacity={domainDim ? 0.2 : isNeighbor ? 1 : 0.62}
              className={isBackdrop ? "" : "cursor-pointer"}
              onMouseEnter={isBackdrop ? undefined : () => setSelectedNode(node)}
              onClick={isBackdrop ? undefined : () => openSubNetworkForNode(node)}
            >
              {/* Halo outline for Top 3 Fundamental Hub Nodes */}
              {rStyle && (
                <rect
                  x={-boxW / 2 - 3.5}
                  y="-20.5"
                  width={boxW + 7}
                  height="41"
                  rx="13.5"
                  fill="none"
                  stroke={rStyle.border}
                  strokeWidth="2"
                  strokeDasharray={rankEntry?.rank === 1 ? undefined : "4 2"}
                  opacity="0.85"
                />
              )}
              <rect
                x={-boxW / 2}
                y="-17"
                width={boxW}
                height="34"
                rx="11"
                fill={isSelected ? "#0b3b3c" : "white"}
                stroke={isSelected ? "#0f766e" : rStyle ? rStyle.bg : meta.stroke}
                strokeWidth={isSelected || rStyle ? "2.4" : "1.5"}
              />
              <text
                x="-6"
                y="4"
                textAnchor="middle"
                fontSize="10.5"
                fontWeight="700"
                fill={isSelected ? "white" : "#0f172a"}
              >
                {label.length > 26 ? `${label.slice(0, 24)}…` : label}
              </text>
              <circle
                cx={boxW / 2 - 11}
                cy="0"
                r="7.5"
                fill={isSelected ? "#14b8a6" : meta.badgeBg}
                stroke={meta.stroke}
                strokeWidth="1"
              />
              <text
                x={boxW / 2 - 11}
                y="3.5"
                textAnchor="middle"
                fontSize="10"
                fontWeight="800"
                fill={isSelected ? "white" : meta.text}
              >
                +
              </text>
              {/* Floating Rank #1 / #2 / #3 Badge */}
              {rankEntry && rStyle && (
                <g transform={`translate(${-boxW / 2 + 22}, -21)`}>
                  <rect
                    x="-26"
                    y="-9"
                    width="52"
                    height="17"
                    rx="8.5"
                    fill={rStyle.bg}
                    stroke="white"
                    strokeWidth="1.5"
                  />
                  <text
                    x="0"
                    y="3"
                    textAnchor="middle"
                    fontSize="9.5"
                    fontWeight="800"
                    fill={rStyle.text}
                  >
                    ★ #{rankEntry.rank}
                  </text>
                </g>
              )}
            </g>
          );
        })}
      </svg>
    );
  };

  return (
    <div className="space-y-4">
      {/* Breadcrumb Navigation for Multi-Network Drill-Down */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#cbe2de] bg-[#f0fdfa] px-3 py-2">
        <div className="flex flex-wrap items-center gap-1 text-xs">
          <GitBranch className="h-3.5 w-3.5 text-[#0f766e] mr-1" />
          {networkStack.map((net, idx) => (
            <React.Fragment key={net.id}>
              {idx > 0 && <ChevronRight className="h-3.5 w-3.5 text-[#5b7876]" />}
              <button
                type="button"
                onClick={() => jumpToStackIndex(idx)}
                className={`px-2 py-1 rounded-lg font-semibold transition ${
                  idx === networkStack.length - 1
                    ? "bg-[#0f766e] text-white"
                    : "text-[#0b3b3c] hover:bg-[#ccfbf1]"
                }`}
              >
                {idx === 0 ? bi("Peta Utama", "Main Map") : `Lv.${idx + 1}: ${net.title.split(":").slice(-1)[0].trim().slice(0, 26)}`}
              </button>
            </React.Fragment>
          ))}
        </div>

        <div className="flex items-center gap-2">
          {networkStack.length > 1 && (
            <Button variant="outline" size="sm" onClick={() => jumpToStackIndex(networkStack.length - 2)}>
              <ArrowLeft className="h-3.5 w-3.5" />
              {bi("Kembali ke Jaringan Sebelumnya", "Back to Previous Network")}
            </Button>
          )}
          <Badge variant={isDemoData ? "info" : "success"}>
            {isDemoData
              ? bi("PETA SISTEM DINAMIS", "DYNAMIC SYSTEM MAP")
              : bi("TERVERIFIKASI", "VERIFIED")}
          </Badge>
        </div>
      </div>

      {/* Title & Domain Filter Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-bold text-[#0b3b3c]">
            {lang === "id" ? currentNetwork.title : currentNetwork.titleEn}
          </h3>
          <p className="text-xs text-[#5b7876]">
            {currentNetwork.subtitle} •{" "}
            <span className="font-semibold text-[#0f766e]">
              {bi("Klik 1x pada isu mana saja untuk langsung membuka jaringan barunya (peta utama menjadi overlay di belakang)!", "Click any issue once to open its sub-network (the main map stays as a dimmed overlay behind)!")}
            </span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => setActiveDomain("all")}
            className={`px-2.5 py-1 rounded-lg text-xs font-medium border transition ${
              activeDomain === "all"
                ? "bg-[#0f766e] text-white border-[#0f766e]"
                : "bg-white text-[#5b7876] border-[var(--pm-border)] hover:bg-[#f0faf8]"
            }`}
          >
            {bi("Semua", "All")}
          </button>
          {(Object.keys(DOMAIN_META) as CldDomain[]).map((d) => (
            <button
              key={d}
              type="button"
              onClick={() => setActiveDomain(d)}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium border transition ${
                activeDomain === d
                  ? "bg-[#0b3b3c] text-white border-[#0b3b3c]"
                  : "bg-white text-[#5b7876] border-[var(--pm-border)] hover:bg-[#f0faf8]"
              }`}
            >
              {lang === "id" ? DOMAIN_META[d].idLabel.split("&")[0].trim() : DOMAIN_META[d].enLabel.split("&")[0].trim()}
            </button>
          ))}

          <div className="flex items-center gap-1 ml-1 border-l border-[var(--pm-border)] pl-2">
            <Button variant="outline" size="sm" onClick={() => setZoom((z) => Math.max(0.75, +(z - 0.1).toFixed(2)))} aria-label="Zoom out">
              <ZoomOut className="h-3.5 w-3.5" />
            </Button>
            <Button variant="outline" size="sm" onClick={() => setZoom((z) => Math.min(1.4, +(z + 0.1).toFixed(2)))} aria-label="Zoom in">
              <ZoomIn className="h-3.5 w-3.5" />
            </Button>
            <Button variant="outline" size="sm" onClick={() => setZoom(1)} aria-label="Reset zoom">
              <RotateCcw className="h-3.5 w-3.5" />
            </Button>
          </div>
        </div>
      </div>

      {/* Top 3 Most Fundamental Hub Issues Strip */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5">
        {currentRanking.top3.map((entry) => {
          const rs = RANK_STYLE[entry.rank];
          const label = lang === "id" ? entry.node.label : entry.node.labelEn || entry.node.label;
          return (
            <button
              key={entry.node.id}
              type="button"
              onMouseEnter={() => setSelectedNode(entry.node)}
              onClick={() => openSubNetworkForNode(entry.node)}
              className={`text-left rounded-xl border px-3 py-2.5 transition hover:shadow-md flex items-start gap-2.5 ${rs.badgeClass}`}
            >
              <span
                className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[11px] font-extrabold shrink-0"
                style={{ backgroundColor: rs.bg, color: rs.text }}
              >
                <Award className="h-3 w-3" /> #{entry.rank}
              </span>
              <div className="min-w-0 flex-1">
                <p className="text-xs font-bold truncate">{label}</p>
                <p className="text-[11px] opacity-85">
                  {entry.totalConnections} {bi("titik temu", "connections")} • {entry.crossDomains} {bi("domain", "domains")} •{" "}
                  <span className="underline">{bi("Klik buka jaringan", "Click to expand")}</span>
                </p>
              </div>
            </button>
          );
        })}
      </div>

      {/* Main Complex CLD Canvas — First Network becomes dimmed overlay when a Sub-Network is opened */}
      <div className="relative rounded-2xl border border-[var(--pm-border)] bg-white overflow-hidden shadow-sm">
        {/* Base Layer: First / Root Network */}
        <div
          className={`overflow-auto transition-all duration-300 ${
            isOverlayOpen ? "opacity-25 blur-[1.5px] scale-[0.99] pointer-events-none select-none" : ""
          }`}
        >
          <div style={{ transform: `scale(${isOverlayOpen ? 1 : zoom})`, transformOrigin: "top left", width: `${100 / (isOverlayOpen ? 1 : zoom)}%` }}>
            {renderNetworkSvg(rootNetwork, isOverlayOpen)}
          </div>
        </div>

        {/* Active Sub-Network Overlay Layer */}
        {isOverlayOpen && (
          <div
            className="absolute inset-0 z-10 bg-[#0b3b3c]/20 backdrop-blur-[2px] flex items-center justify-center p-2.5 sm:p-4"
            onClick={() => jumpToStackIndex(0)}
          >
            <div
              className="w-full h-full rounded-2xl border-2 border-[#0f766e] bg-white/95 shadow-2xl flex flex-col overflow-hidden"
              onClick={(e) => e.stopPropagation()}
            >
              {/* Sub-Network Header Bar */}
              <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 border-b border-[#cbe2de] bg-[#f0fdfa]">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <Badge variant="default">Level {networkStack.length}</Badge>
                    <h4 className="text-sm font-bold text-[#0b3b3c] truncate">
                      {lang === "id" ? currentNetwork.title : currentNetwork.titleEn}
                    </h4>
                  </div>
                  <p className="text-[11px] text-[#5b7876] truncate">
                    {bi(
                      "Peta utama tampil sebagai overlay di belakang • Klik simpul mana saja untuk membuka level berikutnya",
                      "Main map sits as background overlay • Click any node to open the next deeper level"
                    )}
                  </p>
                </div>
                <div className="flex items-center gap-1.5 shrink-0">
                  {networkStack.length > 2 && (
                    <Button variant="outline" size="sm" onClick={() => jumpToStackIndex(networkStack.length - 2)}>
                      <ArrowLeft className="h-3.5 w-3.5" />
                      {bi("Sebelumnya", "Back")}
                    </Button>
                  )}
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => jumpToStackIndex(0)}
                    aria-label={bi("Tutup sub-jaringan", "Close sub-network")}
                  >
                    <X className="h-3.5 w-3.5" />
                    {bi("Tutup", "Close")}
                  </Button>
                </div>
              </div>

              {/* Interactive Sub-Network SVG */}
              <div className="flex-1 overflow-auto bg-white">
                <div style={{ transform: `scale(${zoom})`, transformOrigin: "top left", width: `${100 / zoom}%` }}>
                  {renderNetworkSvg(currentNetwork, false)}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Interactive Inspector & One-Click "Buka Jaringan Baru" */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-3">
        <div className="rounded-xl border border-[#99f6e4] bg-[#f0fdfa] p-3.5 text-xs space-y-2">
          <div className="flex items-start justify-between gap-2">
            <div>
              <p className="font-bold text-[#0b3b3c]">
                {bi("Faktor Terpilih:", "Selected Issue:")}{" "}
                <span className="text-[#0f766e]">
                  {selectedNode ? (lang === "id" ? selectedNode.label : selectedNode.labelEn || selectedNode.label) : "-"}
                </span>
              </p>
              <p className="text-[#335a58] mt-1">
                {selectedNode ? (lang === "id" ? selectedNode.description : selectedNode.descriptionEn || selectedNode.description) : ""}
              </p>
            </div>
          </div>
          {selectedNode && (
            <Button
              type="button"
              size="sm"
              className="w-full"
              onClick={() => openSubNetworkForNode(selectedNode)}
            >
              <Layers className="h-3.5 w-3.5" />
              {bi("Buka Jaringan Baru dari Isu Ini →", "Open New Sub-Network from This Issue →")}
            </Button>
          )}
        </div>

        <div className="rounded-xl border border-[var(--pm-border)] bg-white p-3.5 text-xs space-y-1.5">
          <p className="font-semibold text-[#0b3b3c]">
            {bi("Lingkaran Umpan Balik:", "Feedback Loop:")}{" "}
            <span className="text-[#b45309]">
              {selectedLoop ? `${selectedLoop.id} — ${lang === "id" ? selectedLoop.name : selectedLoop.nameEn || selectedLoop.name}` : "-"}
            </span>
          </p>
          <p className="text-[#5b7876]">
            {selectedLoop ? (lang === "id" ? selectedLoop.summary : selectedLoop.summaryEn || selectedLoop.summary) : ""}
          </p>
        </div>

        <div className="rounded-xl border border-[var(--pm-border)] bg-[#f7fbfa] p-3.5 text-xs space-y-1.5">
          <p className="font-semibold text-[#0b3b3c] flex items-center gap-1.5">
            <Info className="h-3.5 w-3.5 text-[#0f766e]" />
            {bi("Panduan Eksplorasi Peta", "Map Exploration Guide")}
          </p>
          <p className="text-[#5b7876]">
            <strong className="text-[#0f766e]">(+)</strong> {bi("Searah", "Same")} •{" "}
            <strong className="text-[#dc2626]">(-)</strong> {bi("Berlawanan", "Opposite")} •{" "}
            <strong className="text-[#0b3b3c]">(||)</strong> {bi("Jeda waktu", "Delay")}
          </p>
          <p className="text-[#5b7876]">
            <strong className="text-[#b45309]">R</strong> = {bi("Penguat", "Reinforcing")} •{" "}
            <strong className="text-[#0f766e]">B</strong> = {bi("Penyeimbang", "Balancing")} •{" "}
            <strong className="text-[#0b3b3c]">(+)</strong> {bi("di simpul = bisa dibuka jadi jaringan baru.", "on node = expandable sub-network.")}
          </p>
        </div>
      </div>
    </div>
  );
};
