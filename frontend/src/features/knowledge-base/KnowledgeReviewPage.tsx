import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, X } from "lucide-react";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Alert, Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Pagination } from "@/components/ui/data-table";
import { ConfirmDialog } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/input";
import { useTranslation } from "@/lib/i18n";
import { canPerformAction } from "@/lib/permissions";
import { knowledgeService } from "@/services/knowledge-service";
import { useAuthStore } from "@/stores/auth-store";
import { useUiStore } from "@/stores/ui-store";
import type { ReviewQueueItem } from "@/types/workspace";

export function KnowledgeReviewPage() {
  const user = useAuthStore((s) => s.user);
  const addToast = useUiStore((s) => s.addToast);
  const { bi } = useTranslation();
  const queryClient = useQueryClient();
  const canReview = canPerformAction(user, "knowledge:review") || canPerformAction(user, "knowledge:write");

  const [page, setPage] = useState(1);
  const [notesById, setNotesById] = useState<Record<string, string>>({});
  const [rejectTarget, setRejectTarget] = useState<ReviewQueueItem | null>(null);

  const queueQuery = useQuery({
    queryKey: ["knowledge", "review-queue", page, 20],
    queryFn: ({ signal }) => knowledgeService.getReviewQueue(page, 20, signal),
  });

  const reviewMutation = useMutation({
    mutationFn: async ({
      item,
      decision,
    }: {
      item: ReviewQueueItem;
      decision: "approved" | "rejected" | "needs_revision";
    }) => {
      const reviewerId = user?.email || "reviewer";
      const note = notesById[item.record_id];
      await knowledgeService.reviewEntityOrClaim(item.item_type, item.record_id, decision, reviewerId, note);
      if (
        decision === "approved" &&
        ["entity", "relation", "claim", "issue", "program", "policy", "evidence", "document"].includes(item.item_type)
      ) {
        await knowledgeService.publishCandidate({
          source_record_id: item.record_id,
          item_type: item.item_type as "entity" | "relation" | "claim",
          reviewer_id: reviewerId,
          note,
        });
      }
    },
    onSuccess: (_, vars) => {
      setRejectTarget(null);
      queryClient.invalidateQueries({ queryKey: ["knowledge"] });
      addToast({
        title: `Candidate ${vars.decision}`,
        description: `Record ${vars.item.record_id} updated.`,
        variant: vars.decision === "approved" ? "success" : "info",
      });
    },
  });

  const totalPages = queueQuery.data ? Math.max(1, Math.ceil(queueQuery.data.total / queueQuery.data.page_size)) : 1;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Tinjau & Verifikasi Bukti", "Knowledge Review")}</h1>
        <p className="text-sm text-[var(--pm-text-muted)]">
          {bi(
            "Lapisan 02 → Lapisan 03/04 — Verifikasi oleh manusia sebelum dipublikasikan ke Pengetahuan Terpercaya",
            "Layer 02 → Layer 03/04 — Human-in-the-loop verification before publishing to Trusted Knowledge"
          )}
        </p>
      </div>

      <Alert variant="info">
        {bi(
          "Kandidat hasil ekstraksi tidak pernah otomatis dipublikasikan. Keputusan peninjau dicatat dan selalu menjaga jejak sumber aslinya.",
          "Extracted candidates are never automatically published to Trusted Knowledge. Reviewer decisions are audited and preserve source provenance."
        )}
      </Alert>

      {queueQuery.isLoading ? (
        <LoadingState message={bi("Memuat antrean tinjauan...", "Loading review queue...")} />
      ) : queueQuery.isError ? (
        <ErrorState description={bi("Gagal memuat antrean tinjauan.", "Failed to load review queue.")} onRetry={() => queueQuery.refetch()} />
      ) : (queueQuery.data?.items.length ?? 0) === 0 ? (
        <EmptyState
          title={bi("Antrean tinjauan kosong", "Review queue is empty")}
          description={bi("Tidak ada kandidat ekstraksi yang menunggu persetujuan saat ini.", "No unreviewed extraction candidates are currently waiting for approval.")}
        />
      ) : (
        <div className="space-y-4">
          {queueQuery.data?.items.map((item) => (
            <Card key={item.record_id}>
              <CardHeader className="flex flex-row items-start justify-between gap-2">
                <div>
                  <CardTitle>{item.summary}</CardTitle>
                  <CardDescription>
                    {item.item_type.toUpperCase()} • {item.record_id} • Source: {item.source_type}
                  </CardDescription>
                </div>
                <div className="flex gap-1.5">
                  <Badge variant="warning">{item.review_status}</Badge>
                  <Badge variant="default">{item.verification_status}</Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <Textarea
                  label="Reviewer Notes"
                  placeholder="Optional justification or correction notes..."
                  value={notesById[item.record_id] || ""}
                  onChange={(e) => setNotesById((prev) => ({ ...prev, [item.record_id]: e.target.value }))}
                />
                {canReview && (
                  <div className="flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      disabled={reviewMutation.isPending}
                      onClick={() => reviewMutation.mutate({ item, decision: "approved" })}
                    >
                      <Check className="h-4 w-4" />
                      Approve & Publish
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={reviewMutation.isPending}
                      onClick={() => reviewMutation.mutate({ item, decision: "needs_revision" })}
                    >
                      Request Revision
                    </Button>
                    <Button
                      size="sm"
                      variant="destructive"
                      disabled={reviewMutation.isPending}
                      onClick={() => setRejectTarget(item)}
                    >
                      <X className="h-4 w-4" />
                      Reject
                    </Button>
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
          <Pagination page={page} totalPages={totalPages} onPageChange={setPage} />
        </div>
      )}

      <ConfirmDialog
        open={Boolean(rejectTarget)}
        onClose={() => setRejectTarget(null)}
        onConfirm={() => rejectTarget && reviewMutation.mutate({ item: rejectTarget, decision: "rejected" })}
        title="Reject Extracted Candidate"
        description={`Are you sure you want to reject ${rejectTarget?.record_id}? Rejected candidates will not enter Trusted Knowledge.`}
        confirmLabel="Reject Candidate"
      />
    </div>
  );
}
