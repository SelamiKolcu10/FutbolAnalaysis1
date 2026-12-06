/**
 * netfootball tasarım belirteçleri — web ve React Native'in tek kaynağı.
 *
 * Yön (Faz 9): "maç gecesi". Koyu temada gece laciverti yüzeyler ve projektör sarısı tek vurgu;
 * açık temada aynı aile (lacivert mürekkep, koyu altın vurgu). Takım sayfalarında kulübün kendi
 * rengi ikinci vurgudur (`@nf/domain` `teamTheme`, kontrasta göre ayarlanır). Turuncu-kırmızı
 * `highlight` seçili oyuncu / dikkat. Kontrastlar `tests/tokens.test.ts` ile korunur.
 */

export type ColorRole =
  | "page"
  | "surface"
  | "sunken"
  | "raised"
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
  | "pitch"
  | "pitchLine"
  | "glow"
  | "focus"
  | "onSeqStrong";

export type Palette = Record<ColorRole, string>;

export const light: Palette = {
  page: "#f3f4f7",
  surface: "#ffffff",
  sunken: "#eaecf1",
  raised: "#ffffff",
  ink: "#0b1020",
  inkSecondary: "#3d4560",
  inkMuted: "#5b637c",
  hairline: "#dfe2ea",
  border: "#b9bfcf",
  accent: "#a87a06",
  accentText: "#7a5800",
  onAccent: "#ffffff",
  highlight: "#d9481f",
  highlightText: "#b23a14",
  danger: "#b42318",
  pitch: "#e4eee8",
  pitchLine: "#a3bcae",
  glow: "rgba(168, 122, 6, 0.35)",
  focus: "#a87a06",
  onSeqStrong: "#ffffff",
};

export const dark: Palette = {
  page: "#070b16",
  surface: "#0f1526",
  sunken: "#151d33",
  raised: "#1a2340",
  ink: "#eef1f8",
  inkSecondary: "#b8c0d6",
  inkMuted: "#8f99b5",
  hairline: "#1f2944",
  border: "#34406a",
  accent: "#f6c344",
  accentText: "#f6c344",
  onAccent: "#0b1020",
  highlight: "#ff6b4a",
  highlightText: "#ff8a6e",
  danger: "#ff7a70",
  pitch: "#0b231b",
  pitchLine: "#2a5443",
  glow: "rgba(246, 195, 68, 0.55)",
  focus: "#f6c344",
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

export const radius = { none: 0, sm: 4, md: 8, lg: 12, full: 9999 } as const;

/** Yükselti: yalnız açılır katmanlar ve öne çıkan kartlar (her kutuya değil). */
export const shadow = {
  sm: "0 1px 2px rgba(7, 11, 22, 0.12)",
  md: "0 8px 24px rgba(7, 11, 22, 0.18)",
  lg: "0 18px 48px rgba(7, 11, 22, 0.32)",
} as const;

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

