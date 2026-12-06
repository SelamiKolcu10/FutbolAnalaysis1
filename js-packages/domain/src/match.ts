import type { IndicatorOut, MatchSummaryOut } from "@nf/api-client";

/**
 * Maç sonrası raporu: göstergeler takımın kendi sezon tabanına göre (z). |z| ≥ 1,5 "dikkat çeken";
 * betimseldir — sık görülür (Wyscout 3 ligde takım-maçların %45'inde en az biri), neden göstermez.
 */
export const NOTABLE_Z = 1.5;

interface IndicatorDef {
  label: string;
  format: (value: number) => string;
}

const num = (digits: number) => (v: number) =>
  v.toLocaleString("tr-TR", { minimumFractionDigits: digits, maximumFractionDigits: digits });

const DEFS: Record<string, IndicatorDef> = {
  passes: { label: "Başarılı pas", format: num(0) },
  action_share: { label: "Aksiyon payı", format: (v) => `%${Math.round(v * 100)}` },
  xt: { label: "xT katkısı", format: num(2) },
  shots: { label: "Şut", format: num(0) },
  pass_efficiency: { label: "Topun dolaşımı", format: num(2) },
  press_chains: { label: "Pres zinciri", format: num(0) },
};

export function indicatorLabel(key: string): string {
  return DEFS[key]?.label ?? key;
}

export function formatIndicator(key: string, value: number | null | undefined): string {
  if (value == null) return "—";
  return (DEFS[key]?.format ?? num(2))(value);
}

/** z'yi işaretli yazar: +2,1 / −0,4; tanımsızsa "—". */
export function formatZ(z: number | null | undefined): string {
  if (z == null) return "—";
  const text = Math.abs(z).toLocaleString("tr-TR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  return `${z < 0 ? "−" : "+"}${text}`;
}

export function isNotable(indicator: Pick<IndicatorOut, "z">): boolean {
  return indicator.z != null && Math.abs(indicator.z) >= NOTABLE_Z;
}

/** "2–1 G" / "0–0 B" / "1–3 M" (takımın bakışından). */
export function resultLabel(m: Pick<MatchSummaryOut, "goals_for" | "goals_against">): string {
  if (m.goals_for == null || m.goals_against == null) return "–";
  const outcome = m.goals_for > m.goals_against ? "G" : m.goals_for < m.goals_against ? "M" : "B";
  return `${m.goals_for}–${m.goals_against} ${outcome}`;
}

export function formatMatchDate(kickoff: string | null | undefined): string {
  if (!kickoff) return "tarih yok";
  return new Date(kickoff).toLocaleDateString("tr-TR", { day: "numeric", month: "short", year: "numeric" });
}
