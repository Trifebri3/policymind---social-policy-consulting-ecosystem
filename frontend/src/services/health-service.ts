import { apiClient } from "@/lib/api-client";

export interface HealthResponse {
  status: string;
  app_name?: string;
  version?: string;
  environment?: string;
}

export async function fetchHealthStatus(signal?: AbortSignal): Promise<HealthResponse> {
  const resp = await apiClient.get<HealthResponse>("/health", { signal });
  return resp.data;
}

export async function fetchOverviewCounts(signal?: AbortSignal): Promise<{
  documentsTotal: number | null;
  workflowsTotal: number | null;
  synthesesTotal: number | null;
}> {
  const [docs, wfs, syns] = await Promise.allSettled([
    apiClient.get<{ total?: number }>("/documents", { params: { page: 1, page_size: 1 }, signal }),
    apiClient.get<{ total?: number }>("/workflows/analyses", { params: { page: 1, page_size: 1 }, signal }),
    apiClient.get<{ total?: number }>("/synthesis/analyses", { params: { page: 1, page_size: 1 }, signal }),
  ]);

  return {
    documentsTotal: docs.status === "fulfilled" ? (docs.value.data.total ?? 0) : null,
    workflowsTotal: wfs.status === "fulfilled" ? (wfs.value.data.total ?? 0) : null,
    synthesesTotal: syns.status === "fulfilled" ? (syns.value.data.total ?? 0) : null,
  };
}
