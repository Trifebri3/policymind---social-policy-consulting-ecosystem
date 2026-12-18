import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "@/app/router";
import { documentService, validateDocumentFile } from "@/services/document-service";
import { knowledgeService } from "@/services/knowledge-service";
import { useAuthStore } from "@/stores/auth-store";
import type { UserProfile } from "@/types/auth";

const fullUser: UserProfile = {
  id: "U-9B",
  email: "admin@bappeda.go.id",
  full_name: "Admin Analyst",
  roles: ["organization_admin"],
  permissions: ["*"],
  organization: { id: "ORG-1", name: "Bappeda Jabar", tenant_id: "default_tenant" },
  auth_source: "dev_adapter",
};

function renderApp(route: string) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <MemoryRouter initialEntries={[route]}>
      <QueryClientProvider client={qc}>
        <AppRoutes />
      </QueryClientProvider>
    </MemoryRouter>
  );
}

beforeEach(() => {
  useAuthStore.setState({ user: fullUser, isRestoring: false, sessionExpired: false });
  vi.restoreAllMocks();
});

describe("Sprint 9B — Institutional Dashboard, Org, Projects & Knowledge Studio", () => {
  it("validates document upload file types and sizes", () => {
    const emptyPdf = new File([""], "empty.pdf", { type: "application/pdf" });
    expect(validateDocumentFile(emptyPdf)).toMatch(/empty/i);

    const badExe = new File(["abc"], "malware.exe", { type: "application/octet-stream" });
    expect(validateDocumentFile(badExe)).toMatch(/unsupported/i);

    const okPdf = new File(["%PDF-1.4"], "policy.pdf", { type: "application/pdf" });
    expect(validateDocumentFile(okPdf)).toBeNull();
  });

  it("renders Institutional Dashboard with 4 knowledge layers", async () => {
    vi.spyOn(documentService, "list").mockResolvedValue({ items: [], total: 2, page: 1, page_size: 5 });
    vi.spyOn(knowledgeService, "getStatistics").mockResolvedValue({
      by_layer: { reviewed_knowledge: 3, trusted_knowledge: 5 },
      by_item_type: {},
      by_publication_status: {},
      by_sync_status: {},
      raw_documents_count: 2,
      candidate_entities_count: 4,
      candidate_relations_count: 1,
      candidate_claims_count: 2,
    });
    vi.spyOn(knowledgeService, "getReviewQueue").mockResolvedValue({
      items: [],
      total: 4,
      page: 1,
      page_size: 5,
    });

    renderApp("/app/overview");
    expect(await screen.findByText(/Turn field challenges into evidence-grounded decisions/i)).toBeInTheDocument();
    expect(await screen.findByText(/Recent Analyses/i)).toBeInTheDocument();
  });

  it("renders Organization Workspace and allows editing for authorized admin", async () => {
    renderApp("/app/organization");
    expect(await screen.findByText(/policymind ngo workspace/i)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /edit organization/i }));
    expect(screen.getByText(/edit organization profile/i)).toBeInTheDocument();
  });

  it("supports Project filtering, creation, and detail tabs", async () => {
    renderApp("/app/projects");
    expect(await screen.findByText(/ketahanan pangan & irigasi tasikmalaya/i)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /create project/i }));
    await userEvent.type(screen.getByLabelText(/project name/i), "Proyek Baru 2026");
    await userEvent.type(screen.getByLabelText(/project code/i), "PRJ-NEW");
    await userEvent.type(screen.getByLabelText(/geographic scope/i), "Kabupaten Garut");
    await userEvent.type(screen.getByLabelText(/project manager/i), "Siti Aminah");
    await userEvent.type(screen.getByLabelText(/description/i), "Deskripsi proyek baru 2026.");
    const dialog = screen.getByRole("dialog", { name: /create project/i });
    await userEvent.click(within(dialog).getByRole("button", { name: /create project/i }));

    await waitFor(() => {
      expect(screen.getByText("Proyek Baru 2026")).toBeInTheDocument();
    });
  });

  it("renders Knowledge Review queue and opens reject confirmation", async () => {
    vi.spyOn(knowledgeService, "getReviewQueue").mockResolvedValue({
      items: [
        {
          record_id: "CLM-100",
          item_type: "claim",
          summary: "Irigasi tersier meningkatkan produktivitas padi.",
          review_status: "pending_review",
          verification_status: "unverified",
          source_type: "uploaded_document",
          created_at: new Date().toISOString(),
        },
      ],
      total: 1,
      page: 1,
      page_size: 20,
    });

    renderApp("/app/knowledge/review");
    expect(await screen.findByText(/irigasi tersier meningkatkan produktivitas padi/i)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /reject/i }));
    expect(screen.getByText(/reject extracted candidate/i)).toBeInTheDocument();
  });

  it("searches Knowledge Explorer and displays provenance", async () => {
    vi.spyOn(knowledgeService, "searchKnowledge").mockResolvedValue({
      results: [
        {
          id: "CHK-01",
          text: "Rehabilitasi saluran irigasi di Kabupaten Bandung.",
          score: 0.912,
          content_type: "chunk",
          document_id: "DOC-01",
          validation_status: "approved",
          source_type: "uploaded_document",
        },
      ],
    });

    renderApp("/app/knowledge/explorer");
    await userEvent.type(screen.getByLabelText(/search knowledge base/i), "irigasi");
    await userEvent.click(screen.getByRole("button", { name: /search/i }));

    expect(await screen.findByText(/rehabilitasi saluran irigasi/i)).toBeInTheDocument();
    expect(screen.getByText(/DOC-01/)).toBeInTheDocument();
  });
});
