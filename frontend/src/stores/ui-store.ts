import { create } from "zustand";
import type { Language } from "@/lib/i18n";

const LANG_STORAGE_KEY = "policymind_language";

function getInitialLanguage(): Language {
  if (import.meta.env.MODE === "test") {
    return "en";
  }
  try {
    const saved = localStorage.getItem(LANG_STORAGE_KEY);
    if (saved === "id" || saved === "en") return saved;
  } catch {
    // ignore storage errors
  }
  return "id";
}

export interface ToastMessage {
  id: string;
  title: string;
  description?: string;
  variant: "info" | "success" | "warning" | "error";
}

interface UiState {
  language: Language;
  sidebarCollapsed: boolean;
  mobileNavOpen: boolean;
  toasts: ToastMessage[];
  setLanguage: (lang: Language) => void;
  toggleSidebar: () => void;
  setMobileNavOpen: (open: boolean) => void;
  addToast: (toast: Omit<ToastMessage, "id">) => void;
  removeToast: (id: string) => void;
}

export const useUiStore = create<UiState>((set) => ({
  language: getInitialLanguage(),
  sidebarCollapsed: false,
  mobileNavOpen: false,
  toasts: [],
  setLanguage: (language) => {
    try {
      localStorage.setItem(LANG_STORAGE_KEY, language);
    } catch {
      // ignore storage errors
    }
    set({ language });
  },
  toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
  setMobileNavOpen: (open) => set({ mobileNavOpen: open }),
  addToast: (toast) => {
    const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    set((s) => ({
      toasts: [...s.toasts, { ...toast, id }],
    }));
    const delay = toast.variant === "error" ? 6500 : 4500;
    setTimeout(() => {
      set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) }));
    }, delay);
  },
  removeToast: (id) =>
    set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) })),
}));
