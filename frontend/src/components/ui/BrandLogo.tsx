import { cn } from "@/lib/utils";

interface BrandLogoProps {
  variant?: "hero" | "sidebar";
  collapsed?: boolean;
  className?: string;
}

export function BrandLogo({ variant = "sidebar", collapsed = false, className }: BrandLogoProps) {
  if (variant === "hero") {
    return (
      <div className={cn("relative flex flex-col items-center justify-center text-center", className)}>
        <div className="relative mb-3">
          <div
            aria-hidden="true"
            className="pm-animate-glow absolute -inset-4 rounded-full bg-gradient-to-tr from-teal-200/70 via-emerald-100/60 to-cyan-100/60 blur-2xl"
          />
          <div className="pm-animate-float relative flex h-24 w-24 items-center justify-center rounded-3xl bg-white/95 p-3.5 shadow-[0_14px_38px_-10px_rgba(15,118,110,0.2)] ring-1 ring-teal-100 backdrop-blur-sm transition-transform duration-500 hover:scale-105">
            <img
              src="/logo.png"
              alt="PolicyMind Logo"
              className="h-full w-full object-contain drop-shadow-xs select-none"
            />
          </div>
        </div>
        <h1 className="text-2xl font-extrabold tracking-tight text-[#0b3b3c]">
          Policy<span className="text-[#0f766e]">Mind</span>
        </h1>
        <p className="mt-0.5 text-[11px] font-semibold tracking-[0.18em] uppercase text-[#5b7876]">
          Social Policy Consulting Ecosystem
        </p>
      </div>
    );
  }

  return (
    <div className={cn("flex items-center gap-2.5 overflow-hidden group", className)}>
      <div className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-white to-teal-50/90 p-1.5 ring-1 ring-teal-200/70 shadow-xs transition-all duration-300 group-hover:ring-teal-400/80 group-hover:scale-105">
        <img
          src="/logo.png"
          alt="PolicyMind"
          className="h-full w-full object-contain"
        />
      </div>
      {!collapsed && (
        <div className="min-w-0 transition-opacity duration-200">
          <p className="text-sm font-bold tracking-tight text-[#0b3b3c] leading-tight">
            Policy<span className="text-[#0f766e]">Mind</span>
          </p>
          <p className="text-[10px] font-medium tracking-wider text-[#5b7876] truncate">
            SOCIAL POLICY ECOSYSTEM
          </p>
        </div>
      )}
    </div>
  );
}
