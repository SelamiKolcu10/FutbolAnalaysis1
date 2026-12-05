import type { ObservedImpact, PlayerImpactOut, TeamImpactOut } from "@nf/api-client";

/**
 * "Giderse ne olur?" Değerler göreli düşüştür: 0.12 = oyuncu yokken takım metriği %12 düşer.
 * Simüle etki yapısaldır (oyuncu sezon pas ağından çıkarılır, yerine kimse gelmez); gözlenen etki
 * oyuncunun gerçekten oynamadığı maçlardandır. Faz 3'te ikisinin uyumu zayıf (Spearman ≈ +0.16),
 * bu yüzden ikisi her zaman yan yana gösterilir, tek skora indirgenmez.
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

/** Yapısal metrik; pas hacmi yalnızca oyuncunun pas payını ölçtüğü için varsayılan değil. */
export const DEFAULT_IMPACT_METRIC: ImpactMetricKey = "global_efficiency";

/** Gözlenen etki için gereken en az yok/var maçı (motorun `min_matches` varsayılanı). */
export const MIN_OBSERVED_MATCHES = 3;

export function isImpactMetric(key: string | null | undefined): key is ImpactMetricKey {
  return key != null && key in DEFS;
}

/** Sonuçtaki metrikler, motorun sırasıyla. */
export function impactMetrics(impact: Pick<TeamImpactOut, "metrics">): ImpactMetricDef[] {
  return impact.metrics.filter(isImpactMetric).map((k) => DEFS[k]);
}

export const impactMetric = (key: ImpactMetricKey): ImpactMetricDef => DEFS[key];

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
