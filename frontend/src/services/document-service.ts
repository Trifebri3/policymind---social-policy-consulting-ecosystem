import { apiClient } from "@/lib/api-client";
import type {
  DocumentUploadResponse,
  PaginatedDocumentsResponse,
} from "@/types/workspace";

export const ALLOWED_EXTENSIONS = ["pdf", "docx", "txt", "csv", "xlsx", "html", "json"];
export const MAX_UPLOAD_BYTES = 25 * 1024 * 1024; // 25 MB

export function validateDocumentFile(file: File): string | null {
  const ext = file.name.split(".").pop()?.toLowerCase() || "";
  if (!ALLOWED_EXTENSIONS.includes(ext)) {
    return `Unsupported file type '.${ext}'. Supported: ${ALLOWED_EXTENSIONS.join(", ").toUpperCase()}.`;
  }
  if (file.size === 0) {
    return "File is empty (0 bytes).";
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    return "File exceeds 25 MB upload limit.";
  }
  return null;
}

export const documentService = {
  async list(page = 1, pageSize = 20, signal?: AbortSignal): Promise<PaginatedDocumentsResponse> {
    const resp = await apiClient.get<PaginatedDocumentsResponse>("/documents", {
      params: { page, page_size: pageSize },
      signal,
    });
    return resp.data;
  },

  async uploadFile(
    file: File,
    onProgress?: (percent: number) => void,
    signal?: AbortSignal
  ): Promise<DocumentUploadResponse> {
    const formData = new FormData();
    formData.append("file", file);
    const resp = await apiClient.post<DocumentUploadResponse>("/documents/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      signal,
      onUploadProgress: (evt) => {
        if (onProgress && evt.total) {
          onProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      },
    });
    return resp.data;
  },

  async getDetail(documentId: string, signal?: AbortSignal): Promise<Record<string, unknown>> {
    const resp = await apiClient.get<Record<string, unknown>>(`/documents/${documentId}`, { signal });
    return resp.data;
  },

  async getChunks(documentId: string, page = 1, pageSize = 20, signal?: AbortSignal): Promise<{
    items: Array<{ chunk_id: string; chunk_index: number; text: string; language: string; page?: number | null }>;
    total: number;
  }> {
    const resp = await apiClient.get(`/documents/${documentId}/chunks`, {
      params: { page, page_size: pageSize },
      signal,
    });
    return resp.data;
  },
};
