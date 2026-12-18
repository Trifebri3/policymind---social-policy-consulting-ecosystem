import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Alert, Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { useTranslation } from "@/lib/i18n";
import { knowledgeService } from "@/services/knowledge-service";

export function KnowledgeExplorerPage() {
  const { bi } = useTranslation();
  const [queryText, setQueryText] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("");
  const [validationFilter, setValidationFilter] = useState("all");

  const searchQuery = useQuery({
    queryKey: ["knowledge", "explorer", submittedQuery],
    queryFn: ({ signal }) => knowledgeService.searchKnowledge(submittedQuery, 20, signal),
    enabled: submittedQuery.trim().length > 0,
  });

  const results = (searchQuery.data?.results || []).filter(
    (r) => validationFilter === "all" || r.validation_status === validationFilter
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Jelajah Pengetahuan", "Knowledge Explorer")}</h1>
        <p className="text-sm text-[var(--pm-text-muted)]">
          {bi(
            "Lapisan 04 (Pengetahuan Terpercaya) — Cari fakta terverifikasi, klaim, dan jejak sumber aslinya",
            "Layer 04 (Trusted Knowledge) — Search verified knowledge, claims, and source provenance"
          )}
        </p>
      </div>

      <Alert variant="info">
        {bi(
          "Kemiripan semantik menunjukkan kesamaan topik, bukan bukti sebab-akibat ilmiah. Selalu periksa status validasi dan sumber aslinya.",
          "Semantic similarity indicates topical relevance, not scientific or empirical proof. Always inspect validation_status and source provenance."
        )}
      </Alert>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          setSubmittedQuery(queryText);
        }}
        className="flex flex-col sm:flex-row gap-3"
      >
        <div className="relative flex-1">
          <Search className="h-4 w-4 absolute left-3 top-3 text-[var(--pm-text-muted)]" />
          <input
            aria-label="Search knowledge base"
            placeholder="Search approved issues, claims, policies, or evidence..."
            value={queryText}
            onChange={(e) => setQueryText(e.target.value)}
            className="w-full h-10 pl-9 pr-3 rounded-[var(--pm-radius-md)] border border-[var(--pm-border)] bg-[var(--pm-surface)] text-sm"
          />
        </div>
        <Select
          aria-label="Filter by validation status"
          value={validationFilter}
          onChange={(e) => setValidationFilter(e.target.value)}
          options={[
            { value: "all", label: "All Validation Statuses" },
            { value: "approved", label: "Approved" },
            { value: "reviewed", label: "Reviewed" },
            { value: "unvalidated", label: "Unvalidated" },
          ]}
        />
        <Button type="submit">{bi("Cari", "Search")}</Button>
      </form>

      {!submittedQuery ? (
        <EmptyState
          title={bi("Cari di Basis Pengetahuan PolicyMind", "Search POLICYMIND Knowledge Base")}
          description={bi("Masukkan topik pembangunan, nama kebijakan, atau indikator untuk menelusuri catatan berbasis bukti.", "Enter a development topic, policy name, or indicator to explore grounded knowledge records.")}
        />
      ) : searchQuery.isLoading ? (
        <LoadingState message={bi("Mencari di Basis Pengetahuan...", "Searching Knowledge Base...")} />
      ) : searchQuery.isError ? (
        <ErrorState description={bi("Pencarian pengetahuan gagal.", "Knowledge search failed.")} onRetry={() => searchQuery.refetch()} />
      ) : results.length === 0 ? (
        <EmptyState title={bi("Tidak ada hasil yang cocok", "No matching records")} description={bi("Coba kata kunci lain atau perluas filter validasi.", "Try another query or broaden validation filters.")} />
      ) : (
        <div className="space-y-3">
          {results.map((r) => (
            <Card key={r.id}>
              <CardHeader className="flex flex-row items-start justify-between gap-2">
                <div>
                  <CardTitle className="text-sm">{r.content_type.toUpperCase()} • {r.id}</CardTitle>
                  <CardDescription>Source Document: {r.document_id} • Score: {r.score.toFixed(3)}</CardDescription>
                </div>
                <div className="flex gap-1.5">
                  <Badge variant={r.validation_status === "approved" ? "success" : "warning"}>
                    {r.validation_status}
                  </Badge>
                  <Badge>{r.source_type}</Badge>
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-[var(--pm-text)]">{r.text}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
