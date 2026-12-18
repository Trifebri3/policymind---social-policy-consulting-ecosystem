import { apiClient, type NormalizedApiError } from "@/lib/api-client";
import type { ProjectRecord, ProjectStatus } from "@/types/workspace";

const PROJECTS_KEY = "policymind_demo_projects";

const SEED_DEMO_PROJECTS: ProjectRecord[] = [
  {
    id: "PRJ-DEMO-01",
    organization_id: "ORG-DEMO-01",
    name: "Ketahanan Pangan & Irigasi Tasikmalaya",
    code: "FOD-TSM-2026",
    description: "Analisis faktor penyebab penurunan produktivitas padi dan opsi intervensi irigasi.",
    domain: "food_security",
    geographic_scope: "Kabupaten Tasikmalaya",
    objectives: ["Identifikasi faktor risiko kekeringan", "Pemetaan program irigasi aktif"],
    sdg_priorities: ["SDG 2", "SDG 6"],
    start_date: "2026-01-15",
    end_date: "2026-12-31",
    project_manager: "Dr. Rina Kusuma",
    members: ["analyst@policymind.id", "reviewer@policymind.id"],
    status: "active",
    is_demo_data: true,
  },
  {
    id: "PRJ-DEMO-02",
    organization_id: "ORG-DEMO-01",
    name: "Mitigasi Banjir Wilayah Hulu Citarum",
    code: "CLM-CTR-2026",
    description: "Kajian keterkaitan tata guna lahan hulu dan risiko banjir hilir.",
    domain: "climate",
    geographic_scope: "Kabupaten Bandung",
    objectives: ["Inventarisasi dokumen kebijakan DAS", "Validasi klaim dan bukti lapangan"],
    sdg_priorities: ["SDG 13", "SDG 15"],
    start_date: "2026-02-01",
    end_date: null,
    project_manager: "Budi Santoso",
    members: ["analyst@policymind.id"],
    status: "draft",
    is_demo_data: true,
  },
];

function loadDemoProjects(): ProjectRecord[] {
  const raw = sessionStorage.getItem(PROJECTS_KEY);
  if (raw) return JSON.parse(raw) as ProjectRecord[];
  sessionStorage.setItem(PROJECTS_KEY, JSON.stringify(SEED_DEMO_PROJECTS));
  return SEED_DEMO_PROJECTS;
}

export interface ProjectListParams {
  search?: string;
  status?: ProjectStatus | "all";
  page?: number;
  pageSize?: number;
}

export const projectService = {
  async list(params: ProjectListParams = {}, signal?: AbortSignal): Promise<{
    items: ProjectRecord[];
    total: number;
    is_demo_data: boolean;
  }> {
    try {
      const resp = await apiClient.get<{ items: ProjectRecord[]; total: number }>("/projects", {
        params,
        signal,
      });
      return { ...resp.data, is_demo_data: false };
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      if (apiErr.status === 404 || apiErr.status === 0) {
        let items = loadDemoProjects();
        if (params.search) {
          const q = params.search.toLowerCase();
          items = items.filter(
            (p) =>
              p.name.toLowerCase().includes(q) ||
              p.code.toLowerCase().includes(q) ||
              p.geographic_scope.toLowerCase().includes(q)
          );
        }
        if (params.status && params.status !== "all") {
          items = items.filter((p) => p.status === params.status);
        }
        return { items, total: items.length, is_demo_data: true };
      }
      throw err;
    }
  },

  async getById(id: string, signal?: AbortSignal): Promise<ProjectRecord> {
    try {
      const resp = await apiClient.get<ProjectRecord>(`/projects/${id}`, { signal });
      return { ...resp.data, is_demo_data: false };
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      if (apiErr.status === 404 || apiErr.status === 0) {
        const found = loadDemoProjects().find((p) => p.id === id);
        if (!found) {
          throw { status: 404, code: "PROJECT_NOT_FOUND", message: `Project '${id}' not found.` };
        }
        return found;
      }
      throw err;
    }
  },

  async create(payload: Omit<ProjectRecord, "id" | "organization_id" | "is_demo_data">): Promise<ProjectRecord> {
    try {
      const resp = await apiClient.post<ProjectRecord>("/projects", payload);
      return { ...resp.data, is_demo_data: false };
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      if (apiErr.status === 404 || apiErr.status === 0) {
        const existing = loadDemoProjects();
        const created: ProjectRecord = {
          ...payload,
          id: `PRJ-DEMO-${Date.now().toString(36).toUpperCase()}`,
          organization_id: "ORG-DEMO-01",
          is_demo_data: true,
        };
        sessionStorage.setItem(PROJECTS_KEY, JSON.stringify([created, ...existing]));
        return created;
      }
      throw err;
    }
  },

  async update(id: string, patch: Partial<ProjectRecord>): Promise<ProjectRecord> {
    try {
      const resp = await apiClient.patch<ProjectRecord>(`/projects/${id}`, patch);
      return { ...resp.data, is_demo_data: false };
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      if (apiErr.status === 404 || apiErr.status === 0) {
        const existing = loadDemoProjects();
        const updated = existing.map((p) => (p.id === id ? { ...p, ...patch, is_demo_data: true } : p));
        sessionStorage.setItem(PROJECTS_KEY, JSON.stringify(updated));
        const item = updated.find((p) => p.id === id);
        if (!item) throw { status: 404, code: "PROJECT_NOT_FOUND", message: "Project not found." };
        return item;
      }
      throw err;
    }
  },
};
