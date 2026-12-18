import { useEffect, useState } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import { ErrorBoundary } from "@/components/feedback/states";
import { createQueryClient } from "@/app/query-client";
import { setUnauthorizedHandler } from "@/lib/api-client";
import { authAdapter } from "@/services/auth-adapter";
import { setCacheClearHandler, useAuthStore } from "@/stores/auth-store";

export function AppProviders({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(() => createQueryClient());
  const { setUser, setRestoring, markSessionExpired } = useAuthStore();

  useEffect(() => {
    setCacheClearHandler(() => queryClient.clear());
    setUnauthorizedHandler(() => {
      markSessionExpired();
    });

    let active = true;
    setRestoring(true);
    authAdapter
      .restoreSession()
      .then((user) => {
        if (active) setUser(user);
      })
      .catch(() => {
        if (active) setUser(null);
      });

    return () => {
      active = false;
      setUnauthorizedHandler(null);
    };
  }, [markSessionExpired, setRestoring, setUser]);

  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    </ErrorBoundary>
  );
}
