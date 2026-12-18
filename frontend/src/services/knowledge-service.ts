import { apiClient, type NormalizedApiError } from "@/lib/api-client";
import type {
  ExtractionJobItem,
  KnowledgeStatistics,
  ReviewQueueResponse,
} from "@/types/workspace";

export const knowledgeService = {
  async getStatistics(signal?: AbortSignal): Promise<KnowledgeStatistics> {
    const resp = await apiClient.get<KnowledgeStatistics>("/knowledge/statistics", { signal });
    return resp.data;
  },

  async getReviewQueue(page = 1, pageSize = 20, signal?: AbortSignal): Promise<ReviewQueueResponse> {
    const resp = await apiClient.get<ReviewQueueResponse>("/knowledge/review-queue", {
      params: { page, page_size: pageSize },
      signal,
    });
    return resp.data;
  },

  async publishCandidate(payload: {
    source_record_id: string;
    item_type: "entity" | "relation" | "claim" | "issue" | "program" | "policy" | "evidence" | "document";
    reviewer_id: string;
    note?: string;
  }) {
    const resp = await apiClient.post("/knowledge/publish", payload);
    return resp.data;
  },

  async reviewEntityOrClaim(
    itemType: string,
    recordId: string,
    decision: "approved" | "rejected" | "needs_revision",
    reviewerId: string,
    note?: string
  ) {
    const path =
      itemType === "entity"
        ? `/entities/${recordId}/review`
        : itemType === "relation"
        ? `/relations/${recordId}/review`
        : `/claims/${recordId}/review`;
    const resp = await apiClient.patch(path, {
      review_status: decision,
      reviewer_id: reviewerId,
      reviewer_note: note || null,
    });
    return resp.data;
  },

  async searchKnowledge(query: string, limit = 20, signal?: AbortSignal): Promise<{
    results: Array<{
      id: string;
      text: string;
      score: number;
      content_type: string;
      document_id: string;
      validation_status: string;
      source_type: string;
    }>;
  }> {
    try {
      const resp = await apiClient.post(
        "/retrieval/search",
        { query, top_k: limit, validation_filter: ["approved", "reviewed", "unvalidated"] },
        { signal }
      );
      return resp.data;
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      if (apiErr.status === 404 || apiErr.status === 0) {
        return { results: [] };
      }
      throw err;
    }
  },

  async listExtractionJobs(signal?: AbortSignal): Promise<{ items: ExtractionJobItem[]; is_derived: boolean }> {
    // Derive real extraction status from /documents since dedicated /extraction/jobs is not mounted
    const docsResp = await apiClient.get<{
      items: Array<{
        document_id: string;
        filename: string | null;
        extraction_status: string;
        created_at: string;
      }>;
    }>("/documents", { params: { page: 1, page_size: 20 }, signal });

    const items: ExtractionJobItem[] = docsResp.data.items.map((d) => ({
      job_id: `EXT-${d.document_id}`,
      document_id: d.document_id,
      document_name: d.filename || d.document_id,
      stage: "Text Extraction & Chunking",
      status:
        d.extraction_status === "extracted"
          ? "completed"
          : d.extraction_status === "failed"
          ? "failed"
          : d.extraction_status === "partial" || d.extraction_status === "requires_ocr"
          ? "partially_completed"
          : "completed",
      submitted_at: d.created_at,
      completed_at: d.created_at,
      error_detail:
        d.extraction_status === "requires_ocr"
          ? "Image-only PDF pages detected; OCR not configured."
          : null,
    }));
    return { items, is_derived: true };
  },
};
