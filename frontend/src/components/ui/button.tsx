import * as React from "react";
import { Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "outline" | "ghost" | "destructive";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
}

const variantClasses: Record<NonNullable<ButtonProps["variant"]>, string> = {
  primary:
    "bg-gradient-to-r from-[#0f766e] to-[#14968c] text-white hover:from-[#0d625b] hover:to-[#0f766e] shadow-[0_4px_14px_-3px_rgba(15,118,110,0.35)]",
  secondary:
    "bg-[var(--pm-secondary)] text-[var(--pm-secondary-foreground)] hover:bg-[#d8f3ef]",
  outline:
    "border border-[var(--pm-border)] bg-[var(--pm-surface)] text-[var(--pm-text)] hover:bg-[var(--pm-surface-muted)] hover:border-teal-300",
  ghost: "text-[var(--pm-text)] hover:bg-[var(--pm-secondary)]",
  destructive:
    "bg-[var(--pm-danger)] text-white hover:bg-[#911d14]",
};

const sizeClasses: Record<NonNullable<ButtonProps["size"]>, string> = {
  sm: "h-8 px-3 text-xs",
  md: "h-10 px-4 text-sm",
  lg: "h-11 px-5 text-base",
};

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "primary", size = "md", loading = false, disabled, children, ...props }, ref) => (
    <button
      ref={ref}
      disabled={disabled || loading}
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-[var(--pm-radius-md)] font-medium transition-all duration-200 active:scale-[0.98]",
        "disabled:pointer-events-none disabled:opacity-50 cursor-pointer",
        variantClasses[variant],
        sizeClasses[size],
        className
      )}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
      {children}
    </button>
  )
);
Button.displayName = "Button";
