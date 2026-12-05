/**
 * netfootball tasarım belirteçleri — web ve React Native'in tek kaynağı.
 *
 * Yön: "taktik tahtası". Sıcak nötr kâğıt yüzeyler, tek vurgu rengi (mavi), seçili oyuncu için
 * turuncu. Veri renkleri dataviz doğrulayıcısından geçti (açık yüzey #fcfcfb, koyu #1a1a19):
 * açık `#256abf/#c2570c`, koyu `#3987e5/#d9711f`. Metin vurgusu ayrı tondadır (≥4.5:1).
 */

export type ColorRole =
  | "page"
  | "surface"
  | "sunken"
  | "ink"
  | "inkSecondary"
  | "inkMuted"
  | "hairline"
  | "border"
  | "accent"
  | "accentText"
  | "onAccent"
  | "highlight"
  | "highlightText"
  | "danger"
  | "pitchLine"
  | "focus"
  | "onSeqStrong";

export type Palette = Record<ColorRole, string>;

export const light: Palette = {
  page: "#f9f9f7",
  surface: "#fcfcfb",
  sunken: "#f0efec",
  ink: "#1a1a19",
  inkSecondary: "#52514e",
  inkMuted: "#6b6a65",
  hairline: "#e1e0d9",
  border: "#c3c2b7",
  accent: "#256abf",
  accentText: "#1c5cab",
  onAccent: "#ffffff",
  highlight: "#c2570c",
  highlightText: "#a64a09",
  danger: "#b42318",
  pitchLine: "#c3c2b7",
  focus: "#256abf",
  onSeqStrong: "#ffffff",
};

export const dark: Palette = {
  page: "#0d0d0d",
  surface: "#1a1a19",
  sunken: "#232321",
  ink: "#f0efec",
  inkSecondary: "#c3c2b7",
  inkMuted: "#a3a29a",
  hairline: "#2c2c2a",
  border: "#45443f",
  accent: "#3987e5",
  accentText: "#86b6ef",
  onAccent: "#ffffff",
  highlight: "#d9711f",
  highlightText: "#f0a05c",
  danger: "#f97066",
  pitchLine: "#45443f",
  focus: "#86b6ef",
  onSeqStrong: "#0b0b0b",
};

/** Sıralı (büyüklük) ramp'i: tek ton, açıktan koyuya (dataviz referans mavi 100→700). */
export const sequential = [
  "#cde2fb",
  "#b7d3f6",
  "#9ec5f4",
  "#86b6ef",
  "#6da7ec",
  "#5598e7",
  "#3987e5",
  "#2a78d6",
  "#256abf",
  "#1c5cab",
  "#184f95",
  "#104281",
  "#0d366b",
] as const;

/**
 * Temaya göre sıralı ramp: indeks 0 = "sıfıra yakın" (yüzeye karışır), son indeks = en güçlü.
 * Koyu temada ramp ters çevrilir; zayıf değerler koyu zeminde geri çekilir (dataviz kuralı).
 * Güçlü uçtaki (indeks ≥ 8) hücre üstü metin `onSeqStrong` rengini kullanır.
 */
export const sequentialRamp = { light: [...sequential], dark: [...sequential].reverse() } as const;

export const space = { 0: 0, 1: 4, 2: 8, 3: 12, 4: 16, 5: 24, 6: 32, 7: 48, 8: 64 } as const;

export const radius = { none: 0, sm: 4, md: 8, full: 9999 } as const;

export const font = {
  display: '"Barlow Condensed", "Arial Narrow", sans-serif',
  body: '"IBM Plex Sans", system-ui, -apple-system, "Segoe UI", sans-serif',
} as const;

/** Tip ölçeği (px) ve satır yükseklikleri. */
export const text = {
  xs: { size: 12, line: 16 },
  sm: { size: 14, line: 20 },
  md: { size: 16, line: 24 },
  lg: { size: 20, line: 28 },
  xl: { size: 24, line: 28 },
  "2xl": { size: 32, line: 34 },
  "3xl": { size: 48, line: 48 },
} as const;

export const motion = { fast: 120, base: 180, easeOut: "cubic-bezier(0.2, 0.8, 0.2, 1)" } as const;

export const breakpoints = { sm: 375, md: 768, lg: 1024, xl: 1440 } as const;

