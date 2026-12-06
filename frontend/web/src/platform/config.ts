/** Ortam ayarları (Vite). Geliştirmede API aynı kökendedir (vekil), bu yüzden kök boş. Kiracı
 * ayar değildir: girişte erişim anahtarından gelir. */
export const config = {
  apiBase: import.meta.env.VITE_API_BASE ?? "",
} as const;
