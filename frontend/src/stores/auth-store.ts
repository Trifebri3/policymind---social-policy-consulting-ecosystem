import { create } from "zustand";
import { setApiTenantId } from "@/lib/api-client";
import type { UserProfile } from "@/types/auth";

let onCacheClear: (() => void) | null = null;
export function setCacheClearHandler(fn: (() => void) | null): void {
  onCacheClear = fn;
}

interface AuthState {
  user: UserProfile | null;
  isRestoring: boolean;
  sessionExpired: boolean;
  setUser: (user: UserProfile | null) => void;
  setRestoring: (restoring: boolean) => void;
  markSessionExpired: () => void;
  clearSession: () => void;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  isRestoring: true,
  sessionExpired: false,
  setUser: (user) => {
    const prevTenant = get().user?.organization.tenant_id;
    const nextTenant = user?.organization.tenant_id;
    if (prevTenant && nextTenant && prevTenant !== nextTenant && onCacheClear) {
      onCacheClear();
    }
    setApiTenantId(nextTenant ?? null);
    set({ user, sessionExpired: false, isRestoring: false });
  },
  setRestoring: (isRestoring) => set({ isRestoring }),
  markSessionExpired: () => {
    setApiTenantId(null);
    if (onCacheClear) onCacheClear();
    set({ user: null, sessionExpired: true, isRestoring: false });
  },
  clearSession: () => {
    setApiTenantId(null);
    if (onCacheClear) onCacheClear();
    set({ user: null, sessionExpired: false, isRestoring: false });
  },
}));
