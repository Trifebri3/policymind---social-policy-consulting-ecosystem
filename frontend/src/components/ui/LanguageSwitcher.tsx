import { Globe } from "lucide-react";
import { cn } from "@/lib/utils";
import { useUiStore } from "@/stores/ui-store";

export function LanguageSwitcher({ className }: { className?: string }) {
  const { language, setLanguage } = useUiStore();

  return (
    <div
      role="group"
      aria-label="Language switcher"
      className={cn(
        "inline-flex items-center gap-1 rounded-full border border-[var(--pm-border)] bg-white p-0.5 shadow-xs",
        className
      )}
    >
      <Globe className="h-3.5 w-3.5 text-[#0f766e] ml-1.5 mr-0.5" aria-hidden="true" />
      <button
        type="button"
        onClick={() => setLanguage("id")}
        className={cn(
          "rounded-full px-2 py-0.5 text-[11px] font-bold transition-all cursor-pointer",
          language === "id"
            ? "bg-[#0f766e] text-white shadow-xs"
            : "text-[var(--pm-text-muted)] hover:text-[#0f766e]"
        )}
      >
        ID
      </button>
      <button
        type="button"
        onClick={() => setLanguage("en")}
        className={cn(
          "rounded-full px-2 py-0.5 text-[11px] font-bold transition-all cursor-pointer",
          language === "en"
            ? "bg-[#0f766e] text-white shadow-xs"
            : "text-[var(--pm-text-muted)] hover:text-[#0f766e]"
        )}
      >
        EN
      </button>
    </div>
  );
}
