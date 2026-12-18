import axios, { AxiosError } from "axios";
import { describe, expect, it, vi } from "vitest";
import { normalizeAxiosError, queryKeys, setApiTenantId } from "@/lib/api-client";
import { setCacheClearHandler, useAuthStore } from "@/stores/auth-store";
import type { UserProfile } from "@/types/auth";

describe("Sprint 10A — API Error Normalization, Query Keys & Cache Isolation", () => {
  it("normalizes standard HTTP error codes and network/timeout/cancel states", () => {
    const makeErr = (status: number, code?: string) =>
      new AxiosError<{ detail?: string; error_code?: string }>(
        "err",
        code,
        { headers: { "X-Request-Id": "req-abc" } } as never,
        undefined,
        status > 0
          ? ({ status, data: {}, headers: { "x-request-id": "req-abc" } } as never)
          : undefined
      );

    expect(normalizeAxiosError(makeErr(400)).code).toBe("BAD_REQUEST");
    expect(normalizeAxiosError(makeErr(401)).code).toBe("UNAUTHORIZED");
    expect(normalizeAxiosError(makeErr(403)).code).toBe("FORBIDDEN");
    expect(normalizeAxiosError(makeErr(404)).code).toBe("NOT_FOUND");
    expect(normalizeAxiosError(makeErr(409)).code).toBe("CONFLICT");
    expect(normalizeAxiosError(makeErr(413)).code).toBe("PAYLOAD_TOO_LARGE");
    expect(normalizeAxiosError(makeErr(422)).code).toBe("VALIDATION_ERROR");
    expect(normalizeAxiosError(makeErr(429)).code).toBe("RATE_LIMITED");
    expect(normalizeAxiosError(makeErr(500)).code).toBe("INTERNAL_ERROR");
    expect(normalizeAxiosError(makeErr(503)).code).toBe("SERVICE_UNAVAILABLE");
    expect(normalizeAxiosError(makeErr(0, "ECONNABORTED")).code).toBe("TIMEOUT");
    expect(normalizeAxiosError(makeErr(0)).code).toBe("NETWORK_ERROR");
    expect(
      normalizeAxiosError(
        new axios.Cancel("cancelled") as unknown as AxiosError<{ detail?: string; error_code?: string }>
      ).code
    ).toBe("REQUEST_CANCELLED");
  });

  it("scopes queryKeys by tenantId and clears cache on tenant switch or logout", () => {
    setApiTenantId("tenant-one");
    expect(queryKeys.documents(1, 20)).toEqual(["documents", "tenant-one", { page: 1, pageSize: 20 }]);

    const clearSpy = vi.fn();
    setCacheClearHandler(clearSpy);

    const userA: UserProfile = {
      id: "U1",
      email: "a@org.id",
      full_name: "A",
      roles: ["viewer"],
      permissions: ["overview:read"],
      organization: { id: "O1", name: "Org A", tenant_id: "tenant-a" },
      auth_source: "dev_adapter",
    };
    const userB: UserProfile = {
      ...userA,
      organization: { id: "O2", name: "Org B", tenant_id: "tenant-b" },
    };

    useAuthStore.getState().setUser(userA);
    useAuthStore.getState().setUser(userB);
    expect(clearSpy).toHaveBeenCalledTimes(1);

    useAuthStore.getState().clearSession();
    expect(clearSpy).toHaveBeenCalledTimes(2);
    setCacheClearHandler(null);
  });
});
