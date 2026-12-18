import { useUiStore } from "@/stores/ui-store";

export type Language = "id" | "en";

const translations = {
  id: {
    // Common & Toast
    toastSuccess: "Berhasil",
    toastError: "Gagal",
    toastWarning: "Perhatian",
    toastInfo: "Info",
    signOut: "Keluar",
    changePassword: "Ubah Kata Sandi",
    checkingApi: "Memeriksa API...",
    backendOffline: "Backend Offline",
    apiConnected: "API Terhubung",
    newProject: "Proyek Baru",
    uploadDocument: "Unggah Dokumen",

    // Nav Groups
    "nav.group.WORKSPACE": "RUANG KERJA",
    "nav.group.KNOWLEDGE": "PENGETAHUAN ORGANISASI",
    "nav.group.ADMINISTRATION": "PENGATURAN",

    // Nav Items
    "nav.item.Beranda": "Beranda",
    "nav.item.Mulai Analisis": "Mulai Analisis",
    "nav.item.Program Saya": "Program Saya",
    "nav.item.Dokumen & Laporan": "Dokumen & Laporan",
    "nav.item.Basis Pengetahuan": "Basis Pengetahuan",
    "nav.item.Profil Organisasi": "Profil Organisasi",
    "nav.item.Anggota & Akses": "Anggota & Akses",
    "nav.item.Pengaturan": "Pengaturan",
    "nav.item.Asisten Kebijakan": "Mulai Analisis",
    "nav.item.Overview": "Beranda",
    "nav.item.Organization": "Organisasi",
    "nav.item.Projects": "Proyek",
    "nav.item.My Tasks": "Tugas Saya",
    "nav.item.Document Repository": "Gudang Dokumen",
    "nav.item.Extraction Pipeline": "Ekstraksi Data",
    "nav.item.Knowledge Review": "Tinjau & Verifikasi Bukti",
    "nav.item.Knowledge Explorer": "Jelajah Pengetahuan",
    "nav.item.Operations Center": "Pusat Operasi",
    "nav.item.New Analysis": "Analisis Baru",
    "nav.item.Analysis History": "Riwayat Analisis",
    "nav.item.Knowledge Graph": "Graf Pengetahuan",
    "nav.item.System Thinking": "Peta Sebab-Akibat",
    "nav.item.SDG Alignment": "Keselarasan SDGs",
    "nav.item.Policy Repository": "Daftar Kebijakan",
    "nav.item.Program Registry": "Daftar Program",
    "nav.item.Program Matching": "Pencocokan Program",
    "nav.item.Portfolio Optimization": "Optimasi Portofolio",
    "nav.item.Decision Reports": "Laporan Keputusan",
    "nav.item.Members": "Anggota Tim",
    "nav.item.Roles & Permissions": "Peran & Hak Akses",
    "nav.item.Organization Settings": "Pengaturan Organisasi",
    "nav.item.Audit Trail": "Catatan Aktivitas",
    "nav.item.Notifications": "Notifikasi",
    "nav.item.Account Profile": "Profil Akun",

    // Auth
    "auth.title": "Masuk ke Ruang Kerja",
    "auth.subtitle": "Pahami kompleksitas masalah. Rancang keputusan berbasis bukti.",
    "auth.emailLabel": "Email Instansi",
    "auth.passwordLabel": "Kata Sandi",
    "auth.forgotPassword": "Lupa kata sandi?",
    "auth.requestAccess": "Minta akses",
    "auth.signIn": "Masuk",
    "auth.guideTitle": "Panduan Masuk & Penjelasan Singkat",
    "auth.guideBody":
      "PolicyMind membantu instansi memetakan akar masalah, hubungan sebab-akibat, keselarasan SDGs, dan pilihan program terbaik berbasis bukti.",
    "auth.guideAdmin": "Admin Penuh:",
    "auth.guideAnalyst": "Analis:",
    "auth.guidePassNote": "(kata sandi min. 6 karakter)",
    "auth.loginSuccessTitle": "Login Berhasil",
    "auth.loginFailedTitle": "Login Gagal",

    // Dashboard
    "dash.title": "Dasbor Instansi",
    "dash.workspace": "Ruang Kerja Aktif",
    "dash.guideTitle": "Panduan Singkat: Cara Kerja PolicyMind",
    "dash.guideSubtitle": "Alur kerja sederhana dari pengumpulan data hingga rekomendasi kebijakan berbasis bukti.",
    "dash.step1Title": "1. Kumpulkan Sumber",
    "dash.step1Desc": "Unggah dokumen PDF, laporan, atau data masalah di menu Sumber Pengetahuan.",
    "dash.step2Title": "2. Tinjau Bukti",
    "dash.step2Desc": "Verifikasi temuan otomatis di Tinjau & Verifikasi Bukti agar hanya fakta valid yang dipakai.",
    "dash.step3Title": "3. Analisis Akar Masalah",
    "dash.step3Desc": "Petakan sebab-akibat, dampak, dan target SDGs di menu Analisis Kebijakan.",
    "dash.step4Title": "4. Pilih Program Terbaik",
    "dash.step4Desc": "Bandingkan efektivitas & anggaran program di Optimasi Portofolio lalu ekspor laporan.",
  },
  en: {
    // Common & Toast
    toastSuccess: "Success",
    toastError: "Failed",
    toastWarning: "Warning",
    toastInfo: "Info",
    signOut: "Sign Out",
    changePassword: "Change Password",
    checkingApi: "Checking API...",
    backendOffline: "Backend Offline",
    apiConnected: "API Connected",
    newProject: "New Project",
    uploadDocument: "Upload Document",

    // Nav Groups
    "nav.group.WORKSPACE": "WORKSPACE",
    "nav.group.KNOWLEDGE": "ORGANIZATIONAL KNOWLEDGE",
    "nav.group.ADMINISTRATION": "SETTINGS",

    // Nav Items
    "nav.item.Beranda": "Home",
    "nav.item.Mulai Analisis": "Start Analysis",
    "nav.item.Program Saya": "My Programs",
    "nav.item.Dokumen & Laporan": "Documents & Reports",
    "nav.item.Basis Pengetahuan": "Knowledge Base",
    "nav.item.Profil Organisasi": "Organization Profile",
    "nav.item.Anggota & Akses": "Members & Access",
    "nav.item.Pengaturan": "Settings",
    "nav.item.Asisten Kebijakan": "Start Analysis",
    "nav.item.Overview": "Home",
    "nav.item.Organization": "Organization",
    "nav.item.Projects": "Projects",
    "nav.item.My Tasks": "My Tasks",
    "nav.item.Document Repository": "Document Repository",
    "nav.item.Extraction Pipeline": "Extraction Pipeline",
    "nav.item.Knowledge Review": "Knowledge Review",
    "nav.item.Knowledge Explorer": "Knowledge Explorer",
    "nav.item.Operations Center": "Operations Center",
    "nav.item.New Analysis": "New Analysis",
    "nav.item.Analysis History": "Analysis History",
    "nav.item.Knowledge Graph": "Knowledge Graph",
    "nav.item.System Thinking": "System Thinking",
    "nav.item.SDG Alignment": "SDG Alignment",
    "nav.item.Policy Repository": "Policy Repository",
    "nav.item.Program Registry": "Program Registry",
    "nav.item.Program Matching": "Program Matching",
    "nav.item.Portfolio Optimization": "Portfolio Optimization",
    "nav.item.Decision Reports": "Decision Reports",
    "nav.item.Members": "Members",
    "nav.item.Roles & Permissions": "Roles & Permissions",
    "nav.item.Organization Settings": "Organization Settings",
    "nav.item.Audit Trail": "Audit Trail",
    "nav.item.Notifications": "Notifications",
    "nav.item.Account Profile": "Account Profile",

    // Auth
    "auth.title": "Sign in to Workspace",
    "auth.subtitle": "Understand complexity. Shape better decisions.",
    "auth.emailLabel": "Institutional Email",
    "auth.passwordLabel": "Password",
    "auth.forgotPassword": "Forgot password?",
    "auth.requestAccess": "Request access",
    "auth.signIn": "Sign In",
    "auth.guideTitle": "Quick Sign-In Guide & Overview",
    "auth.guideBody":
      "PolicyMind helps institutions map root causes, causal loops, SDG alignment, and optimal evidence-grounded interventions.",
    "auth.guideAdmin": "Full Admin:",
    "auth.guideAnalyst": "Analyst:",
    "auth.guidePassNote": "(password min. 6 characters)",
    "auth.loginSuccessTitle": "Signed in",
    "auth.loginFailedTitle": "Sign-in Failed",

    // Dashboard
    "dash.title": "Institutional Dashboard",
    "dash.workspace": "Active Workspace",
    "dash.guideTitle": "Quick Guide: How PolicyMind Works",
    "dash.guideSubtitle": "A simple step-by-step workflow from source documents to evidence-grounded policy decisions.",
    "dash.step1Title": "1. Gather Sources",
    "dash.step1Desc": "Upload PDF reports or issue data inside Document Repository.",
    "dash.step2Title": "2. Verify Evidence",
    "dash.step2Desc": "Approve or reject extracted claims in Knowledge Review so only trusted facts are used.",
    "dash.step3Title": "3. Map Root Causes",
    "dash.step3Desc": "Explore causal loops, impacts, and SDG targets in Decision Intelligence.",
    "dash.step4Title": "4. Optimize Programs",
    "dash.step4Desc": "Compare program effectiveness and budgets in Portfolio Optimization, then export reports.",
  },
} as const;

export type TranslationKey = keyof typeof translations.en;

export function translate(lang: Language, key: TranslationKey | string, fallback?: string): string {
  const dict = translations[lang] as Record<string, string>;
  return dict[key] ?? fallback ?? key;
}

export function useTranslation() {
  const language = useUiStore((s) => s.language);
  const setLanguage = useUiStore((s) => s.setLanguage);
  return {
    language,
    setLanguage,
    t: (key: TranslationKey | string, fallback?: string) => translate(language, key, fallback),
    bi: (idText: string, enText: string) => (language === "id" ? idText : enText),
  };
}
