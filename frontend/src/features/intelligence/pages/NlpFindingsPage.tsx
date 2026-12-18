import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Alert, Badge } from "@/components/ui/card";
import { DataTable, Tabs } from "@/components/ui/data-table";
import { intelligenceService } from "@/services/intelligence-service";

export function NlpFindingsPage() {
  const [tab, setTab] = useState("entities");

  const entitiesQuery = useQuery({
    queryKey: ["findings", "entities"],
    queryFn: ({ signal }) => intelligenceService.listEntities(1, 20, signal),
    enabled: tab === "entities",
  });

  const relationsQuery = useQuery({
    queryKey: ["findings", "relations"],
    queryFn: ({ signal }) => intelligenceService.listRelations(1, 20, signal),
    enabled: tab === "relations",
  });

  const claimsQuery = useQuery({
    queryKey: ["findings", "claims"],
    queryFn: ({ signal }) => intelligenceService.listClaims(1, 20, signal),
    enabled: tab === "claims",
  });

  return (
    <div className="space-y-4">
      <Alert variant="info">
        Extracted relations and claims reflect document statements or hypotheses, not automatically verified causal
        facts.
      </Alert>

      <Tabs
        activeKey={tab}
        onChange={setTab}
        tabs={[
          { key: "entities", label: "Entities" },
          { key: "relations", label: "Relations" },
          { key: "claims", label: "Claims" },
        ]}
      />

      {tab === "entities" && (
        <FindingsTable
          loading={entitiesQuery.isLoading}
          error={entitiesQuery.isError}
          rows={entitiesQuery.data?.items || []}
          columns={[
            { key: "text", header: "Entity", render: (r: Record<string, unknown>) => String(r.text || r.normalized_name || "") },
            { key: "type", header: "Type", render: (r: Record<string, unknown>) => <Badge>{String(r.entity_type || "")}</Badge> },
            { key: "doc", header: "Document", render: (r: Record<string, unknown>) => String(r.document_id || "—") },
            { key: "status", header: "Validation", render: (r: Record<string, unknown>) => <Badge variant="warning">{String(r.validation_status || "unvalidated")}</Badge> },
          ]}
        />
      )}

      {tab === "relations" && (
        <FindingsTable
          loading={relationsQuery.isLoading}
          error={relationsQuery.isError}
          rows={relationsQuery.data?.items || []}
          columns={[
            { key: "pred", header: "Predicate", render: (r: Record<string, unknown>) => <Badge>{String(r.predicate || "")}</Badge> },
            { key: "causal", header: "Causal Status", render: (r: Record<string, unknown>) => String(r.causal_status || "association") },
            { key: "ev", header: "Evidence Excerpt", render: (r: Record<string, unknown>) => String(r.evidence_text || "—") },
            { key: "val", header: "Validation", render: (r: Record<string, unknown>) => <Badge variant="warning">{String(r.validation_status || "unvalidated")}</Badge> },
          ]}
        />
      )}

      {tab === "claims" && (
        <FindingsTable
          loading={claimsQuery.isLoading}
          error={claimsQuery.isError}
          rows={claimsQuery.data?.items || []}
          columns={[
            { key: "claim", header: "Claim Text", render: (r: Record<string, unknown>) => String(r.claim_text || "") },
            { key: "type", header: "Type", render: (r: Record<string, unknown>) => <Badge>{String(r.claim_type || "")}</Badge> },
            { key: "mod", header: "Modality", render: (r: Record<string, unknown>) => String(r.modality || "asserted") },
            { key: "ver", header: "Verification", render: (r: Record<string, unknown>) => <Badge variant="warning">{String(r.verification_status || "unverified")}</Badge> },
          ]}
        />
      )}
    </div>
  );
}

function FindingsTable({
  loading,
  error,
  rows,
  columns,
}: {
  loading: boolean;
  error: boolean;
  rows: Record<string, unknown>[];
  columns: Array<{ key: string; header: string; render: (r: Record<string, unknown>) => React.ReactNode }>;
}) {
  if (loading) return <LoadingState message="Loading NLP findings..." />;
  if (error) return <ErrorState description="Unable to retrieve NLP findings from backend." />;
  if (rows.length === 0) return <EmptyState title="No records found" description="No extracted items available yet." />;
  return <DataTable rows={rows} columns={columns} />;
}
