import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AssistantPage } from "@/features/assistant/AssistantPage";
import { conversationService } from "@/services/conversation-service";
import { useUiStore } from "@/stores/ui-store";

describe("Asisten Kebijakan (Conversational Workspace)", () => {
  beforeEach(() => {
    useUiStore.getState().setLanguage("id");
    vi.restoreAllMocks();
  });

  it("renders welcome screen with Indonesian prompts and sends message", async () => {
    vi.spyOn(conversationService, "list").mockResolvedValue({ items: [], total: 0 });
    vi.spyOn(conversationService, "create").mockResolvedValue({
      conversation_id: "CONV-TEST-01",
      tenant_id: "default_tenant",
      project_id: "default_project",
      user_id: "user",
      title: "Percakapan Baru",
      status: "active",
      context: {},
      active_run_id: null,
      active_report_id: null,
      workflow_status: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    });
    const sendSpy = vi.spyOn(conversationService, "sendMessage").mockResolvedValue({
      conversation: {
        conversation_id: "CONV-TEST-01",
        tenant_id: "default_tenant",
        project_id: "default_project",
        user_id: "user",
        title: "Banjir Bandung",
        status: "active",
        context: {},
        active_run_id: null,
        active_report_id: null,
        workflow_status: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
      user_message: {
        message_id: "MSG-1",
        conversation_id: "CONV-TEST-01",
        role: "user",
        content: "Mengapa banjir di Kabupaten Bandung terus berulang?",
        intent: "new_policy_analysis",
        metadata: {},
        created_at: new Date().toISOString(),
      },
      assistant_message: {
        message_id: "MSG-2",
        conversation_id: "CONV-TEST-01",
        role: "assistant",
        content: "Analisis selesai.",
        intent: "new_policy_analysis",
        metadata: {},
        created_at: new Date().toISOString(),
      },
      intent: "new_policy_analysis",
      clarification_needed: false,
      workflow_triggered: true,
      run_id: "ORCH-123",
      report_id: null,
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <AssistantPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(screen.getByText("Apa persoalan kebijakan yang sedang dihadapi?")).toBeInTheDocument();
    expect(screen.getByText("1. Ceritakan")).toBeInTheDocument();
    expect(screen.getByText("4. Rencanakan")).toBeInTheDocument();
    expect(screen.getByText("7. Hasilkan")).toBeInTheDocument();
    const quickPrompt = screen.getByText(/Mengapa banjir di Kabupaten Bandung terus berulang\?/i);
    fireEvent.click(quickPrompt);

    await waitFor(() => {
      expect(sendSpy).toHaveBeenCalledWith("CONV-TEST-01", {
        content: "Mengapa banjir di Kabupaten Bandung terus berulang?",
        language: "id",
      });
    });
  });
});
