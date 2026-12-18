import * as React from "react";
import { cn } from "@/lib/utils";

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
}

export const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ className, label, error, helperText, id, ...props }, ref) => {
    const generatedId = React.useId();
    const inputId = id || generatedId;
    return (
      <div className="space-y-1.5">
        {label && (
          <label htmlFor={inputId} className="block text-sm font-medium text-[var(--pm-text)]">
            {label}
          </label>
        )}
        <input
          ref={ref}
          id={inputId}
          aria-invalid={Boolean(error)}
          className={cn(
            "w-full h-10 rounded-[var(--pm-radius-md)] border bg-[var(--pm-surface)] px-3 text-sm text-[var(--pm-text)]",
            "placeholder:text-[var(--pm-text-muted)] transition-colors",
            "disabled:bg-[var(--pm-surface-muted)] disabled:cursor-not-allowed disabled:opacity-60",
            error ? "border-[var(--pm-danger)]" : "border-[var(--pm-border)] focus:border-[var(--pm-primary)]",
            className
          )}
          {...props}
        />
        {error && (
          <p role="alert" className="text-xs text-[var(--pm-danger)]">
            {error}
          </p>
        )}
        {!error && helperText && <p className="text-xs text-[var(--pm-text-muted)]">{helperText}</p>}
      </div>
    );
  }
);
Input.displayName = "Input";

export interface TextareaProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  error?: string;
}

export const Textarea = React.forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ className, label, error, id, ...props }, ref) => {
    const generatedId = React.useId();
    const inputId = id || generatedId;
    return (
      <div className="space-y-1.5">
        {label && (
          <label htmlFor={inputId} className="block text-sm font-medium text-[var(--pm-text)]">
            {label}
          </label>
        )}
        <textarea
          ref={ref}
          id={inputId}
          aria-invalid={Boolean(error)}
          className={cn(
            "w-full min-h-[88px] rounded-[var(--pm-radius-md)] border bg-[var(--pm-surface)] p-3 text-sm text-[var(--pm-text)]",
            "placeholder:text-[var(--pm-text-muted)] disabled:opacity-60",
            error ? "border-[var(--pm-danger)]" : "border-[var(--pm-border)] focus:border-[var(--pm-primary)]",
            className
          )}
          {...props}
        />
        {error && (
          <p role="alert" className="text-xs text-[var(--pm-danger)]">
            {error}
          </p>
        )}
      </div>
    );
  }
);
Textarea.displayName = "Textarea";
