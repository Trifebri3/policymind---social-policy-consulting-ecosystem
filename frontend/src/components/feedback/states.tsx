import * as React from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Inbox, Info, Loader2, X, XCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useTranslation } from "@/lib/i18n";
import { cn } from "@/lib/utils";
import { useUiStore } from "@/stores/ui-store";

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded bg-[var(--pm-secondary)]", className)} />;
}

export function Spinner({ className }: { className?: string }) {
  return <Loader2 className={cn("h-5 w-5 animate-spin text-[var(--pm-primary)]", className)} />;
}

export function LoadingState({ message = "Loading workspace..." }: { message?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 text-sm text-[var(--pm-text-muted)]">
      <Spinner className="h-7 w-7 mb-3" />
      <p>{message}</p>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-[var(--pm-radius-lg)] border border-dashed border-[var(--pm-border)] bg-[var(--pm-surface)] p-10 text-center">
      <Inbox className="h-9 w-9 text-[var(--pm-text-muted)] mb-3" />
      <h4 className="text-base font-semibold text-[var(--pm-text)]">{title}</h4>
      <p className="mt-1 max-w-md text-sm text-[var(--pm-text-muted)]">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({
  title = "Unable to load data",
  description,
  onRetry,
}: {
  title?: string;
  description: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="flex flex-col items-center justify-center rounded-[var(--pm-radius-lg)] border border-[#ecc0c0] bg-[var(--pm-danger-bg)] p-8 text-center"
    >
      <AlertCircle className="h-8 w-8 text-[var(--pm-danger)] mb-2" />
      <h4 className="text-base font-semibold text-[var(--pm-danger)]">{title}</h4>
      <p className="mt-1 max-w-md text-sm text-[var(--pm-text)]">{description}</p>
      {onRetry && (
        <Button variant="outline" size="sm" className="mt-4" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  );
}

const toastConfig = {
  success: {
    icon: CheckCircle2,
    badgeKey: "toastSuccess" as const,
    container: "border-teal-200 border-l-4 border-l-[#0f766e] bg-white",
    iconColor: "text-[#0f766e]",
    badgeClass: "bg-teal-50 text-[#0f766e]",
  },
  error: {
    icon: XCircle,
    badgeKey: "toastError" as const,
    container: "border-rose-200 border-l-4 border-l-[#b42318] bg-white",
    iconColor: "text-[#b42318]",
    badgeClass: "bg-rose-50 text-[#b42318]",
  },
  warning: {
    icon: AlertTriangle,
    badgeKey: "toastWarning" as const,
    container: "border-amber-200 border-l-4 border-l-amber-500 bg-white",
    iconColor: "text-amber-600",
    badgeClass: "bg-amber-50 text-amber-700",
  },
  info: {
    icon: Info,
    badgeKey: "toastInfo" as const,
    container: "border-cyan-200 border-l-4 border-l-cyan-600 bg-white",
    iconColor: "text-cyan-700",
    badgeClass: "bg-cyan-50 text-cyan-800",
  },
} as const;

export function ToastContainer() {
  const { toasts, removeToast } = useUiStore();
  const { t } = useTranslation();
  if (toasts.length === 0) return null;
  return (
    <div
      aria-live="polite"
      className="fixed top-4 right-4 z-[60] flex flex-col gap-2.5 max-w-sm w-full pointer-events-none"
    >
      {toasts.map((toast) => {
        const cfg = toastConfig[toast.variant || "info"];
        const Icon = cfg.icon;
        return (
          <div
            key={toast.id}
            role={toast.variant === "error" ? "alert" : "status"}
            className={cn(
              "pm-animate-fade-up pointer-events-auto flex items-start justify-between gap-3 rounded-[var(--pm-radius-md)] border p-3.5 shadow-[var(--pm-shadow-md)]",
              cfg.container
            )}
          >
            <div className="flex items-start gap-2.5 min-w-0">
              <Icon className={cn("h-5 w-5 shrink-0 mt-0.5", cfg.iconColor)} aria-hidden="true" />
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <span className={cn("rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide", cfg.badgeClass)}>
                    {t(cfg.badgeKey)}
                  </span>
                  <p className="text-sm font-semibold text-[var(--pm-text)] truncate">{toast.title}</p>
                </div>
                {toast.description && (
                  <p className="text-xs text-[var(--pm-text-muted)] mt-1 leading-relaxed">{toast.description}</p>
                )}
              </div>
            </div>
            <button
              type="button"
              onClick={() => removeToast(toast.id)}
              aria-label="Dismiss notification"
              className="text-[var(--pm-text-muted)] hover:text-[var(--pm-text)] shrink-0"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        );
      })}
    </div>
  );
}

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { hasError: boolean; message: string }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, message: "" };
  }

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, message: error.message };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center p-6 bg-[var(--pm-bg)]">
          <ErrorState
            title="Application Error"
            description={this.state.message || "An unexpected rendering error occurred."}
            onRetry={() => window.location.reload()}
          />
        </div>
      );
    }
    return this.props.children;
  }
}
