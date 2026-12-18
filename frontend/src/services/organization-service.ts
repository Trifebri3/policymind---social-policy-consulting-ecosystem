import { apiClient, type NormalizedApiError } from "@/lib/api-client";
import type { OrganizationProfile } from "@/types/workspace";

const ORG_STORAGE_KEY = "policymind_demo_org";

const DEFAULT_DEMO_ORG: OrganizationProfile = {
  id: "ORG-DEMO-01",
  name: "PolicyMind NGO Workspace",
  code: "POLICYMIND-ID",
  organization_type: "NGO / Social Policy",
  country: "Indonesia",
  geographic_scope: "Indonesia",
  description:
    "Ruang kerja terpadu untuk analisis isu sosial, pemetaan akar masalah, perencanaan program, dan penyusunan dokumen kebijakan berbasis bukti.",
  primary_domains: ["food_security", "climate", "economy", "governance"],
  policy_priorities: ["Ketahanan Pangan Daerah", "Adaptasi Perubahan Iklim"],
  sdg_priorities: ["SDG 2", "SDG 6", "SDG 13"],
  status: "active",
  is_demo_data: true,
};

export const organizationService = {
  async getCurrent(signal?: AbortSignal): Promise<OrganizationProfile> {
    try {
      const resp = await apiClient.get<OrganizationProfile>("/organizations/current", { signal });
      return { ...resp.data, is_demo_data: false };
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      if (apiErr.status === 404 || apiErr.status === 0) {
        const raw = sessionStorage.getItem(ORG_STORAGE_KEY);
        return raw ? (JSON.parse(raw) as OrganizationProfile) : DEFAULT_DEMO_ORG;
      }
      throw err;
    }
  },

  async updateCurrent(patch: Partial<OrganizationProfile>): Promise<OrganizationProfile> {
    try {
      const resp = await apiClient.patch<OrganizationProfile>("/organizations/current", patch);
      return { ...resp.data, is_demo_data: false };
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      if (apiErr.status === 404 || apiErr.status === 0) {
        const current = await this.getCurrent();
        const updated = { ...current, ...patch, is_demo_data: true };
        sessionStorage.setItem(ORG_STORAGE_KEY, JSON.stringify(updated));
        return updated;
      }
      throw err;
    }
  },
};
