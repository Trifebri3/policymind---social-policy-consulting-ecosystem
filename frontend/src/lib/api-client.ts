import axios, { AxiosError, type AxiosRequestConfig } from "axios";

export interface NormalizedApiError {
  status: number;
  code: string;
  message: string;
  requestId?: string;
  isCancelled?: boolean;
}

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

let currentTenantId: string | null = null;
let onUnauthorizedHandler: (() => void) | null = null;

export function setApiTenantId(tenantId: string | null): void {
  currentTenantId = tenantId;
}

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorizedHandler = handler;
}

function getCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(new RegExp(`(^| )${name}=([^;]+)`));
  return match ? decodeURIComponent(match[2]) : null;
}

function generateRequestId(): string {
  return `req-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

const HTTP_ERROR_MAP: Record<number, { code: string; message: string }> = {
  400: { code: "BAD_REQUEST", message: "Invalid request parameters." },
  401: { code: "UNAUTHORIZED", message: "Session expired or authentication required." },
  403: { code: "FORBIDDEN", message: "You do not have permission to perform this action." },
  404: { code: "NOT_FOUND", message: "Requested resource was not found." },
  409: { code: "CONFLICT", message: "Resource conflict detected." },
  413: { code: "PAYLOAD_TOO_LARGE", message: "Uploaded file exceeds maximum allowed size." },
  422: { code: "VALIDATION_ERROR", message: "Input validation failed." },
  429: { code: "RATE_LIMITED", message: "Too many requests; please retry shortly." },
  500: { code: "INTERNAL_ERROR", message: "An internal server error occurred." },
  502: { code: "BAD_GATEWAY", message: "Upstream service is temporarily unavailable." },
  503: { code: "SERVICE_UNAVAILABLE", message: "Service is temporarily unavailable." },
};

export function normalizeAxiosError(error: AxiosError<{ detail?: string; error_code?: string }>): NormalizedApiError {
  if (axios.isCancel(error)) {
    return {
      status: 0,
      code: "REQUEST_CANCELLED",
      message: "Request was cancelled.",
      isCancelled: true,
    };
  }
  const status = error.response?.status ?? 0;
  const reqId =
    (error.response?.headers?.["x-request-id"] as string | undefined) ||
    (error.config?.headers?.["X-Request-Id"] as string | undefined);

  if (error.code === "ECONNABORTED") {
    return {
      status: 0,
      code: "TIMEOUT",
      message: "Request timed out while waiting for POLICYMIND server.",
      requestId: reqId,
    };
  }
  if (status === 0) {
    return {
      status: 0,
      code: "NETWORK_ERROR",
      message: "Unable to reach POLICYMIND backend server.",
      requestId: reqId,
    };
  }
  const fallback = HTTP_ERROR_MAP[status] || { code: "API_ERROR", message: "Unexpected API error." };
  return {
    status,
    code: error.response?.data?.error_code || fallback.code,
    message: error.response?.data?.detail || fallback.message,
    requestId: reqId,
  };
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  if (!config.headers.get("X-Request-Id")) {
    config.headers.set("X-Request-Id", generateRequestId());
  }
  if (currentTenantId) {
    config.headers.set("X-Tenant-Id", currentTenantId);
  }
  const csrf = getCookie("csrftoken") || getCookie("XSRF-TOKEN");
  if (csrf && config.method && !["get", "head", "options"].includes(config.method.toLowerCase())) {
    config.headers.set("X-CSRF-Token", csrf);
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError<{ detail?: string; error_code?: string }>) => {
    const config = error.config as (AxiosRequestConfig & { _retryCount?: number }) | undefined;
    const method = (config?.method || "get").toLowerCase();
    const isIdempotentSafe = method === "get" || method === "head";
    const status = error.response?.status ?? 0;

    // Only retry safe idempotent GET/HEAD requests on transient network/503 errors (never POST)
    if (
      !axios.isCancel(error) &&
      isIdempotentSafe &&
      (status === 0 || status === 503) &&
      config &&
      (config._retryCount ?? 0) < 1
    ) {
      config._retryCount = (config._retryCount ?? 0) + 1;
      return apiClient.request(config);
    }

    if (status === 401 && onUnauthorizedHandler) {
      onUnauthorizedHandler();
    }

    return Promise.reject(normalizeAxiosError(error));
  }
);

export const queryKeys = {
  health: ["health"] as const,
  currentUser: ["auth", "me"] as const,
  documents: (page: number, pageSize: number, tenantId = currentTenantId || "default") =>
    ["documents", tenantId, { page, pageSize }] as const,
  workflows: (page: number, pageSize: number, tenantId = currentTenantId || "default") =>
    ["workflows", tenantId, { page, pageSize }] as const,
  syntheses: (page: number, pageSize: number, tenantId = currentTenantId || "default") =>
    ["syntheses", tenantId, { page, pageSize }] as const,
};
