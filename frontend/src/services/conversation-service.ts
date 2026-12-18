import { apiClient } from "@/lib/api-client";

export interface ConversationSummary {
  conversation_id: string;
  tenant_id: string;
  project_id: string;
  user_id: string;
  title: string;
  status: "active" | "archived";
  context: Record<string, unknown>;
  active_run_id: string | null;
  active_report_id: string | null;
  workflow_status: string | null;
  created_at: string;
  updated_at: string;
}

export interface ConversationMessage {
  message_id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  intent: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface ConversationAttachment {
  attachment_id: string;
  conversation_id: string;
  document_id: string;
  filename: string;
  file_type: string;
  extraction_status: string;
  chunk_count: number;
  created_at: string;
}

export interface ConversationDetail extends ConversationSummary {
  messages: ConversationMessage[];
  attachments: ConversationAttachment[];
}

export interface SendMessageResponse {
  conversation: ConversationSummary;
  user_message: ConversationMessage;
  assistant_message: ConversationMessage;
  intent: string;
  clarification_needed: boolean;
  workflow_triggered: boolean;
  run_id: string | null;
  report_id: string | null;
}

export const conversationService = {
  async list(params: { search?: string; status?: string; page?: number; pageSize?: number } = {}) {
    const resp = await apiClient.get<{ items: ConversationSummary[]; total: number }>("/conversations", {
      params: {
        search: params.search || undefined,
        status: params.status || undefined,
        page: params.page || 1,
        page_size: params.pageSize || 30,
      },
    });
    return resp.data;
  },

  async create(payload: { title?: string; project_id?: string } = {}) {
    const resp = await apiClient.post<ConversationSummary>("/conversations", payload);
    return resp.data;
  },

  async get(conversationId: string) {
    const resp = await apiClient.get<ConversationDetail>(`/conversations/${conversationId}`);
    return resp.data;
  },

  async update(conversationId: string, payload: { title?: string; status?: "active" | "archived" }) {
    const resp = await apiClient.patch<ConversationSummary>(`/conversations/${conversationId}`, payload);
    return resp.data;
  },

  async sendMessage(
    conversationId: string,
    payload: { content: string; language: "id" | "en"; use_local_llm?: boolean; skip_clarification?: boolean }
  ) {
    const resp = await apiClient.post<SendMessageResponse>(`/conversations/${conversationId}/messages`, payload);
    return resp.data;
  },

  async attachDocument(conversationId: string, file: File, onProgress?: (pct: number) => void) {
    const form = new FormData();
    form.append("file", file);
    const resp = await apiClient.post<ConversationAttachment>(
      `/conversations/${conversationId}/attachments`,
      form,
      {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (onProgress && evt.total) {
            onProgress(Math.round((evt.loaded * 100) / evt.total));
          }
        },
      }
    );
    return resp.data;
  },

  async generateReport(conversationId: string, language: "id" | "en" = "id") {
    const resp = await apiClient.post<{
      report_id: string;
      report_version: number;
      review_status: string;
      title: string;
    }>(`/conversations/${conversationId}/reports`, null, { params: { language } });
    return resp.data;
  },
};
