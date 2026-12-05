/** Ortam ayarları (Vite). Geliştirmede API aynı kökendedir (vekil), bu yüzden kök boş. */
export const config = {
  apiBase: import.meta.env.VITE_API_BASE ?? "",
  tenantId: import.meta.env.VITE_TENANT_ID ?? "public",
} as const;
