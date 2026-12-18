import { apiClient, type NormalizedApiError } from "@/lib/api-client";
import type {
  CreateAnalysisPayload,
  GraphEdgeItem,
  GraphNodeItem,
  OrchestrationRunResponse,
} from "@/types/intelligence";

export const intelligenceService = {
  async listAnalyses(page = 1, pageSize = 20, signal?: AbortSignal): Promise<{
    items: OrchestrationRunResponse[];
    total: number;
  }> {
    const resp = await apiClient.get("/workflows/analyses", {
      params: { page, page_size: pageSize },
      signal,
    });
    return resp.data;
  },

  async createAndRunAnalysis(payload: CreateAnalysisPayload): Promise<OrchestrationRunResponse> {
    const resp = await apiClient.post<OrchestrationRunResponse>("/workflows/analyses", payload);
    return resp.data;
  },

  async getAnalysis(analysisId: string, signal?: AbortSignal): Promise<OrchestrationRunResponse> {
    const resp = await apiClient.get<OrchestrationRunResponse>(`/workflows/analyses/${analysisId}`, { signal });
    return resp.data;
  },

  async getWorkflowStatus(analysisId: string, signal?: AbortSignal): Promise<Record<string, unknown>> {
    const resp = await apiClient.get(`/workflows/analyses/${analysisId}/status`, { signal });
    return resp.data;
  },

  async cancelAnalysis(analysisId: string): Promise<OrchestrationRunResponse> {
    const resp = await apiClient.post<OrchestrationRunResponse>(`/workflows/analyses/${analysisId}/cancel`);
    return resp.data;
  },

  async resumeAnalysis(analysisId: string): Promise<OrchestrationRunResponse> {
    const resp = await apiClient.post<OrchestrationRunResponse>(`/workflows/analyses/${analysisId}/resume`);
    return resp.data;
  },

  async retryAnalysis(analysisId: string): Promise<OrchestrationRunResponse> {
    const resp = await apiClient.post<OrchestrationRunResponse>(`/workflows/analyses/${analysisId}/retry`);
    return resp.data;
  },

  async submitWorkflowApproval(
    analysisId: string,
    decision: "approved" | "rejected",
    reviewerId: string,
    notes?: string
  ) {
    const resp = await apiClient.post(`/workflows/analyses/${analysisId}/reviews/gate`, {
      decision,
      reviewer_id: reviewerId,
      notes: notes || null,
    });
    return resp.data;
  },

  async listEntities(page = 1, pageSize = 20, signal?: AbortSignal) {
    const resp = await apiClient.get("/entities", { params: { page, page_size: pageSize }, signal });
    return resp.data;
  },

  async listRelations(page = 1, pageSize = 20, signal?: AbortSignal) {
    const resp = await apiClient.get("/relations", { params: { page, page_size: pageSize }, signal });
    return resp.data;
  },

  async listClaims(page = 1, pageSize = 20, signal?: AbortSignal) {
    const resp = await apiClient.get("/claims", { params: { page, page_size: pageSize }, signal });
    return resp.data;
  },

  async getRootCauseAnalysis(rcaId: string, signal?: AbortSignal): Promise<Record<string, unknown> | null> {
    try {
      const resp = await apiClient.get(`/root-cause/analyses/${rcaId}`, { signal });
      return resp.data;
    } catch (err) {
      if ((err as NormalizedApiError).status === 404) return null;
      throw err;
    }
  },

  async getGraphBounded(limit = 30, signal?: AbortSignal): Promise<{
    nodes: GraphNodeItem[];
    relationships: GraphEdgeItem[];
  }> {
    const [nResp, rResp] = await Promise.all([
      apiClient.get<{ items: GraphNodeItem[] }>("/graph/nodes", { params: { page: 1, page_size: limit }, signal }),
      apiClient.get<{ items: GraphEdgeItem[] }>("/graph/relationships", {
        params: { page: 1, page_size: limit },
        signal,
      }),
    ]);
    return { nodes: nResp.data.items || [], relationships: rResp.data.items || [] };
  },

  async getGraphNeighborhood(nodeId: string, signal?: AbortSignal): Promise<{
    nodes: GraphNodeItem[];
    relationships: GraphEdgeItem[];
  }> {
    const resp = await apiClient.get(`/graph/neighborhood/${nodeId}`, { signal });
    return {
      nodes: resp.data.neighbors || resp.data.nodes || [],
      relationships: resp.data.relationships || [],
    };
  },

  async getSystemThinkingAnalysis(stId: string, signal?: AbortSignal): Promise<Record<string, unknown> | null> {
    try {
      const resp = await apiClient.get(`/system-thinking/analyses/${stId}`, { signal });
      return resp.data;
    } catch (err) {
      if ((err as NormalizedApiError).status === 404) return null;
      throw err;
    }
  },

  async getAlignmentAnalysis(alignId: string, signal?: AbortSignal): Promise<Record<string, unknown> | null> {
    try {
      const resp = await apiClient.get(`/alignment/analyses/${alignId}`, { signal });
      return resp.data;
    } catch (err) {
      if ((err as NormalizedApiError).status === 404) return null;
      throw err;
    }
  },

  async getInterventionAnalysis(intId: string, signal?: AbortSignal): Promise<Record<string, unknown> | null> {
    try {
      const resp = await apiClient.get(`/interventions/analyses/${intId}`, { signal });
      return resp.data;
    } catch (err) {
      if ((err as NormalizedApiError).status === 404) return null;
      throw err;
    }
  },

  async getProgramMatchAnalysis(pmId: string, signal?: AbortSignal): Promise<Record<string, unknown> | null> {
    try {
      const resp = await apiClient.get(`/program-matching/analyses/${pmId}`, { signal });
      return resp.data;
    } catch (err) {
      if ((err as NormalizedApiError).status === 404) return null;
      throw err;
    }
  },

  async getPortfolioAnalysis(portId: string, signal?: AbortSignal): Promise<Record<string, unknown> | null> {
    try {
      const resp = await apiClient.get(`/portfolio/analyses/${portId}`, { signal });
      return resp.data;
    } catch (err) {
      if ((err as NormalizedApiError).status === 404) return null;
      throw err;
    }
  },

  async synthesizeAndGenerateReport(workflowRunId: string, tenantId: string) {
    const syn = await apiClient.post("/synthesis/analyze", {
      workflow_run_id: workflowRunId,
      tenant_id: tenantId,
    });
    const rpt = await apiClient.post("/reports/generate", {
      synthesis_id: syn.data.synthesis_id,
      tenant_id: tenantId,
    });
    return { synthesis: syn.data, report: rpt.data };
  },

  async listSyntheses(page = 1, pageSize = 20, signal?: AbortSignal) {
    const resp = await apiClient.get("/synthesis/analyses", { params: { page, page_size: pageSize }, signal });
    return resp.data;
  },

  async listReports(page = 1, pageSize = 20, signal?: AbortSignal) {
    const resp = await apiClient.get("/reports", { params: { page, page_size: pageSize }, signal });
    return resp.data;
  },

  async getReport(reportId: string, signal?: AbortSignal) {
    const resp = await apiClient.get(`/reports/${reportId}`, { signal });
    return resp.data;
  },

  async getReportVersions(reportId: string, signal?: AbortSignal) {
    const resp = await apiClient.get(`/reports/${reportId}/versions`, { signal });
    return resp.data;
  },

  async compareReportVersions(reportId: string, v1: number, v2: number, signal?: AbortSignal) {
    const resp = await apiClient.get(`/reports/${reportId}/versions/compare`, {
      params: { v1, v2 },
      signal,
    });
    return resp.data;
  },

  async reviewReport(
    reportId: string,
    decision: "approve" | "reject" | "request_revision",
    reviewerId: string,
    comments?: string
  ) {
    const resp = await apiClient.patch(`/reports/${reportId}/review`, {
      decision,
      reviewer_id: reviewerId,
      comments: comments || null,
    });
    return resp.data;
  },

  getExportUrl(reportId: string, format: "pdf" | "docx"): string {
    return `${apiClient.defaults.baseURL}/reports/${reportId}/export?format=${format}`;
  },
};
