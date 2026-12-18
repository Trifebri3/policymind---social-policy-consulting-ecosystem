import * as React from "react";
import { ChevronRight } from "lucide-react";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export interface ColumnDef<T> {
  key: string;
  header: string;
  render: (row: T) => React.ReactNode;
}

export function DataTable<T>({
  columns,
  rows,
  emptyMessage = "No records available.",
}: {
  columns: ColumnDef<T>[];
  rows: T[];
  emptyMessage?: string;
}) {
  if (rows.length === 0) {
    return (
      <div className="rounded-[var(--pm-radius-md)] border border-[var(--pm-border)] bg-[var(--pm-surface)] p-8 text-center text-sm text-[var(--pm-text-muted)]">
        {emptyMessage}
      </div>
    );
  }
  return (
    <div className="w-full overflow-x-auto rounded-[var(--pm-radius-md)] border border-[var(--pm-border)] bg-[var(--pm-surface)]">
      <table className="w-full border-collapse text-left text-sm">
        <thead className="border-b border-[var(--pm-border)] bg-[var(--pm-surface-muted)] text-xs uppercase tracking-wide text-[var(--pm-text-muted)]">
          <tr>
            {columns.map((col) => (
              <th key={col.key} className="px-4 py-3 font-medium">
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[var(--pm-border)]">
          {rows.map((row, idx) => (
            <tr key={idx} className="hover:bg-[var(--pm-bg)]">
              {columns.map((col) => (
                <td key={col.key} className="px-4 py-3 text-[var(--pm-text)]">
                  {col.render(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Pagination({
  page,
  totalPages,
  onPageChange,
}: {
  page: number;
  totalPages: number;
  onPageChange: (p: number) => void;
}) {
  return (
    <div className="flex items-center justify-between text-sm text-[var(--pm-text-muted)]">
      <span>
        Page {page} of {Math.max(1, totalPages)}
      </span>
      <div className="flex gap-2">
        <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => onPageChange(page - 1)}>
          Previous
        </Button>
        <Button
          variant="outline"
          size="sm"
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
        >
          Next
        </Button>
      </div>
    </div>
  );
}

export function Tabs({
  tabs,
  activeKey,
  onChange,
}: {
  tabs: { key: string; label: string }[];
  activeKey: string;
  onChange: (key: string) => void;
}) {
  return (
    <div role="tablist" className="flex gap-1 border-b border-[var(--pm-border)]">
      {tabs.map((tab) => (
        <button
          key={tab.key}
          role="tab"
          aria-selected={activeKey === tab.key}
          onClick={() => onChange(tab.key)}
          className={cn(
            "px-4 py-2 text-sm font-medium border-b-2 transition-colors cursor-pointer",
            activeKey === tab.key
              ? "border-[var(--pm-primary)] text-[var(--pm-primary)]"
              : "border-transparent text-[var(--pm-text-muted)] hover:text-[var(--pm-text)]"
          )}
        >
          {tab.label}
        </button>
      ))}
    </div>
  );
}

export function Breadcrumb({ items }: { items: { label: string; to?: string }[] }) {
  return (
    <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs text-[var(--pm-text-muted)]">
      {items.map((item, idx) => (
        <React.Fragment key={item.label}>
          {idx > 0 && <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />}
          {item.to ? (
            <Link to={item.to} className="hover:text-[var(--pm-primary)]">
              {item.label}
            </Link>
          ) : (
            <span className="font-medium text-[var(--pm-text)]">{item.label}</span>
          )}
        </React.Fragment>
      ))}
    </nav>
  );
}
