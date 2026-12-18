import * as React from "react";
import { cn } from "@/lib/utils";

export function Card({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "rounded-[var(--pm-radius-lg)] border border-[var(--pm-border)] bg-[var(--pm-surface)] shadow-[var(--pm-shadow-sm)] transition-all duration-300 hover:shadow-[var(--pm-shadow-md)] hover:border-teal-200/80",
        className
      )}
      {...props}
    />
  );
}

export function CardHeader({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("p-5 pb-3", className)} {...props} />;
}

export function CardTitle({ className, ...props }: React.HTMLAttributes<HTMLHeadingElement>) {
  return <h3 className={cn("text-base font-semibold text-[var(--pm-text)]", className)} {...props} />;
}

export function CardDescription({ className, ...props }: React.HTMLAttributes<HTMLParagraphElement>) {
  return <p className={cn("text-sm text-[var(--pm-text-muted)]", className)} {...props} />;
}

export function CardContent({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("p-5 pt-2", className)} {...props} />;
}

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: "default" | "success" | "warning" | "danger" | "info" | "accent";
}

const badgeStyles: Record<NonNullable<BadgeProps["variant"]>, string> = {
  default: "bg-[var(--pm-secondary)] text-[var(--pm-primary)]",
  success: "bg-[var(--pm-success-bg)] text-[var(--pm-success)]",
  warning: "bg-[var(--pm-warning-bg)] text-[var(--pm-warning)]",
  danger: "bg-[var(--pm-danger-bg)] text-[var(--pm-danger)]",
  info: "bg-[var(--pm-info-bg)] text-[var(--pm-info)]",
  accent: "bg-[#f6efe2] text-[#7c5c26]",
};

export function Badge({ className, variant = "default", ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
        badgeStyles[variant],
        className
      )}
      {...props}
    />
  );
}

export interface AlertProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: "info" | "success" | "warning" | "danger";
  title?: string;
}

const alertStyles: Record<NonNullable<AlertProps["variant"]>, string> = {
  info: "border-[#bfd7e6] bg-[var(--pm-info-bg)] text-[var(--pm-info)]",
  success: "border-[#b7dec9] bg-[var(--pm-success-bg)] text-[var(--pm-success)]",
  warning: "border-[#ead6a7] bg-[var(--pm-warning-bg)] text-[var(--pm-warning)]",
  danger: "border-[#ecc0c0] bg-[var(--pm-danger-bg)] text-[var(--pm-danger)]",
};

export function Alert({ variant = "info", title, className, children, ...props }: AlertProps) {
  return (
    <div
      role="alert"
      className={cn("rounded-[var(--pm-radius-md)] border p-3.5 text-sm", alertStyles[variant], className)}
      {...props}
    >
      {title && <p className="font-semibold mb-1">{title}</p>}
      <div>{children}</div>
    </div>
  );
}
