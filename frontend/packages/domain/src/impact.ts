import type { ObservedImpact, PhaseGroup, PlayerImpactOut, TeamImpactOut } from "@nf/api-client";

/**
 * "Giderse ne olur?" Değerler göreli düşüştür: 0.12 = oyuncu yokken takım metriği %12 düşer.
 * Simüle etki yapısaldır (oyuncu sezon pas ağından çıkarılır, yerine kimse gelmez); gözlenen etki
 * oyuncunun gerçekten oynamadığı maçlardandır. Faz 3'te ikisinin uyumu zayıf (Spearman ≈ +0.16),
 * bu yüzden ikisi her zaman yan yana gösterilir, tek skora indirgenmez.
 *
 * İki görünüm: hücum (pas ağı) ve savunma (pres zinciri, Faz 6g: yalnız hacim, Spearman ≈ +0.15).
 */
export type ImpactMetricKey = "pass_volume" | "global_efficiency" | "clustering" | "algebraic_connectivity";

export interface ImpactMetricDef {
  key: ImpactMetricKey;
  label: string;
  help: string;
}

const DEFS: Record<ImpactMetricKey, ImpactMetricDef> = {
  pass_volume: {
    key: "pass_volume",
    label: "Pas hacmi",
    help: "Takımın başarılı pas sayısı. Simüle düşüş, oyuncunun veren ya da alan olarak katıldığı pasların payıdır.",
  },
  global_efficiency: {
    key: "global_efficiency",
    label: "Topun dolaşımı",
    help: "Ağ verimliliği: oyuncular arasındaki pas yollarının kısalığı. Düşerse top takım içinde daha zor dolaşır.",
  },
  clustering: {
    key: "clustering",
    label: "Üçgen oyunu",
    help: "Takım genelinde pas bağlantılarının kendi aralarında da bağlı olma oranı (kümelenme).",
  },
  algebraic_connectivity: {
    key: "algebraic_connectivity",
    label: "Ağın bütünlüğü",
    help: "Cebirsel bağlantılılık: ağı kopuk gruplara ayırmanın zorluğu. Düşerse takım parçalara bölünmeye yatkınlaşır.",
  },
};

/** Savunma ağı (pres zinciri) metrik tanımları; yalnız doğrulamayı geçen hacim gösterilir. */
const DEFENSIVE_DEFS: Partial<Record<ImpactMetricKey, ImpactMetricDef>> = {
  pass_volume: {
    key: "pass_volume",
    label: "Pres zinciri",
    help: "Takımın pres zinciri sayısı: bir oyuncu baskı yaptıktan sonra 5 saniye içinde takım arkadaşının topu kazanması. Simüle düşüş, oyuncunun baskı yapan ya da topu kazanan olarak katıldığı zincirlerin payıdır. Olay verisinde seyrektir (takım başına sezonda birkaç düzine), bu yüzden tek oyuncunun payı büyük görünebilir.",
  },
};

const DEFENSIVE_NETWORK = "defensive_chain";

/** Yapısal metrik; pas hacmi yalnızca oyuncunun pas payını ölçtüğü için varsayılan değil. */
export const DEFAULT_IMPACT_METRIC: ImpactMetricKey = "global_efficiency";

/** Ağa göre varsayılan metrik: savunmada tek metrik pres zinciri hacmidir. */
export function defaultImpactMetric(network?: string | null): ImpactMetricKey {
  return network === DEFENSIVE_NETWORK ? "pass_volume" : DEFAULT_IMPACT_METRIC;
}

export type ImpactView = "attack" | "defence";
export const IMPACT_VIEWS: readonly ImpactView[] = ["attack", "defence"];

const VIEW_LABEL: Record<ImpactView, string> = { attack: "Hücum", defence: "Savunma" };
const VIEW_HELP: Record<ImpactView, string> = {
  attack: "Pas ağı: oyuncu çıkarılınca topun takım içinde dolaşımı ne kadar bozulur.",
  defence: "Pres zinciri: oyuncu çıkarılınca baskı sonrası top kazanma yapısı ne kadar zayıflar.",
};

/** URL `?faz=savunma` → savunma; diğer her şey hücum. */
export function parseImpactView(value: string | null | undefined): ImpactView {
  return value === "savunma" ? "defence" : "attack";
}

/** Görünümün URL değeri; hücum varsayılan olduğu için parametre yazılmaz. */
export const impactViewParam = (view: ImpactView): string | null => (view === "defence" ? "savunma" : null);

export const impactViewPhase = (view: ImpactView): PhaseGroup =>
  view === "defence" ? "out_of_possession" : "in_possession";

export const impactViewLabel = (view: ImpactView): string => VIEW_LABEL[view];
export const impactViewHelp = (view: ImpactView): string => VIEW_HELP[view];

/** Gözlenen etki için gereken en az yok/var maçı (motorun `min_matches` varsayılanı). */
export const MIN_OBSERVED_MATCHES = 3;

export function isImpactMetric(key: string | null | undefined): key is ImpactMetricKey {
  return key != null && key in DEFS;
}

/** Sonuçtaki metrikler, motorun sırasıyla; etiketler ağa göre (pas ağı / pres zinciri). */
export function impactMetrics(impact: Pick<TeamImpactOut, "metrics"> & { network?: string | null }): ImpactMetricDef[] {
  return impact.metrics.filter(isImpactMetric).map((k) => impactMetric(k, impact.network));
}

export const impactMetric = (key: ImpactMetricKey, network?: string | null): ImpactMetricDef =>
  (network === DEFENSIVE_NETWORK ? DEFENSIVE_DEFS[key] : undefined) ?? DEFS[key];

export interface RankedImpact {
  rank: number; // 1 = en büyük düşüş; eşit değerler aynı sırayı paylaşır
  value: number;
  player: PlayerImpactOut;
}

export function rankImpacts(impact: TeamImpactOut, metric: ImpactMetricKey): RankedImpact[] {
  const rows = impact.players.map((player) => ({ player, value: player.simulated[metric] ?? 0 }));
  rows.sort((p, q) => q.value - p.value || p.player.player_name.localeCompare(q.player.player_name, "tr"));
  return rows.map((r) => ({ ...r, rank: rows.filter((o) => o.value > r.value).length + 1 }));
}

/**
 * Değişim çubuklarının ortak ölçeği (tek eksen): sıfırı içerir, ±`cap`'te kırpılır. Gözlenen etki
 * az maçtan geldiği için tek bir uç değer (örn. +%55) diğer çubukları okunmaz kılmasın.
 */
export function changeDomain(values: readonly number[], cap = 0.25): { lo: number; hi: number } {
  return {
    lo: Math.max(-cap, Math.min(0, ...values)),
    hi: Math.min(cap, Math.max(0, ...values)),
  };
}

export interface BarGeometry {
  zero: number; // sıfır çizgisinin konumu, genişliğin oranı (0–1)
  start: number;
  end: number;
  clipped: boolean; // değer ölçeğin dışında; çubuk kenarda kesilir
}

export function barGeometry(value: number, { lo, hi }: { lo: number; hi: number }): BarGeometry {
  const span = hi - lo;
  if (span <= 0) return { zero: 0, start: 0, end: 0, clipped: value !== 0 };
  const at = (v: number) => (Math.min(hi, Math.max(lo, v)) - lo) / span;
  const zero = at(0);
  const tip = at(value);
  return { zero, start: Math.min(zero, tip), end: Math.max(zero, tip), clipped: value < lo || value > hi };
}

/** Göreli düşüşü değişim olarak yazar: 0.12 → "−%12", −0.03 → "+%3". */
export function formatChange(drop: number): string {
  const pct = Math.round(Math.abs(drop) * 100);
  if (pct === 0) return "%0";
  return `${drop > 0 ? "−" : "+"}%${pct}`;
}

export interface ObservedSummary {
  available: boolean;
  change: string | null;
  basis: string;
}

export function observedSummary(observed: ObservedImpact | null | undefined, metric: ImpactMetricKey): ObservedSummary {
  const value = observed?.effect[metric];
  if (!observed || value === undefined) {
    return {
      available: false,
      change: null,
      basis: `Yeterli yokluk maçı yok (en az ${MIN_OBSERVED_MATCHES} yokken ve ${MIN_OBSERVED_MATCHES} varken)`,
    };
  }
  return {
    available: true,
    change: formatChange(value),
    basis: `${observed.n_absent} maç yokken, ${observed.n_present} maç varken`,
  };
}
