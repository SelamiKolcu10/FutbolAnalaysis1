import type { PhaseGroup } from "@nf/api-client";

const LOCALE = "tr-TR";

export function formatNumber(value: number, digits = 2): string {
  return value.toLocaleString(LOCALE, { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

export function formatMinutes(minutes: number): string {
  return `${Math.round(minutes).toLocaleString(LOCALE)} dk`;
}

export function formatPercent(share: number): string {
  return `%${Math.round(share * 100)}`;
}

const POSITIONS: Record<string, string> = { GK: "Kaleci", DF: "Defans", MD: "Orta saha", FW: "Forvet" };

export function positionLabel(position: string | null | undefined): string {
  if (!position) return "—";
  return POSITIONS[position] ?? position;
}

const PHASES: Record<PhaseGroup, string> = {
  in_possession: "Hücum",
  out_of_possession: "Savunma",
  set_piece: "Duran top",
};

const PHASE_HELP: Record<PhaseGroup, string> = {
  in_possession: "Kurulum, hücum ve hücuma geçiş",
  out_of_possession: "Savunma ve savunmaya geçiş",
  set_piece: "Korner, serbest vuruş, taç",
};

export const phaseLabel = (p: PhaseGroup) => PHASES[p];
export const phaseHelp = (p: PhaseGroup) => PHASE_HELP[p];

/** Arama anahtarı: Türkçe/İngilizce harf farkları (I/ı/İ) ve aksanlar yok sayılır. */
export function searchKey(s: string): string {
  return s
    .toLocaleLowerCase("tr-TR")
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .replace(/ı/g, "i")
    .trim();
}

export function matchesQuery(text: string, query: string): boolean {
  return searchKey(text).includes(searchKey(query));
}

/** Görüntü adı: sağlayıcının kısa adı (örn. "M. Salah"), yoksa soyadı. */
export function labelName(p: { player_name: string; player_short_name?: string | null }): string {
  return p.player_short_name?.trim() || shortName(p.player_name);
}

/** Saha üzerindeki etiket için kısa ad: soyadı (tek kelimelik adlar olduğu gibi). */
export function shortName(name: string): string {
  const parts = name.trim().split(/\s+/);
  return parts[parts.length - 1] ?? name;
}
