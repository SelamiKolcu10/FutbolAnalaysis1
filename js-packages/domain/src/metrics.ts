import type { PhaseGroup, RoleProfileOut } from "@nf/api-client";

export type MetricKey =
  | "pagerank"
  | "betweenness"
  | "clustering"
  | "xt_per90"
  | "actions_per90"
  | "press_out_per90"
  | "press_in_per90";

export interface MetricDef {
  key: MetricKey;
  label: string;
  help: string;
  digits: number;
}

const DEFS: Record<MetricKey, MetricDef> = {
  pagerank: { key: "pagerank", label: "Pas ağı merkeziyeti", help: "Topun takım içinde bu oyuncudan geçme eğilimi (PageRank).", digits: 3 },
  betweenness: { key: "betweenness", label: "Köprü rolü", help: "Takım arkadaşları arasındaki pas yollarında aracılık (arasındalık).", digits: 3 },
  clustering: { key: "clustering", label: "Üçgen oyunu", help: "Pas bağlantılarının kendi aralarında da bağlı olma oranı (kümelenme).", digits: 2 },
  xt_per90: { key: "xt_per90", label: "Tehdit yaratma", help: "Başarılı pas ve top sürmelerle eklenen beklenen tehdit (xT), 90 dakikada.", digits: 3 },
  actions_per90: { key: "actions_per90", label: "Aksiyon hacmi", help: "Bu fazdaki aksiyon sayısı, 90 dakikada.", digits: 1 },
  press_out_per90: { key: "press_out_per90", label: "Pres katkısı", help: "Baskı yaptı ve takım arkadaşı topu kazandı, 90 dakikada.", digits: 2 },
  press_in_per90: { key: "press_in_per90", label: "Pres sonrası kazanım", help: "Arkadaşının baskısından sonra topu kazandı, 90 dakikada.", digits: 2 },
};

const ORDER: Record<PhaseGroup, MetricKey[]> = {
  in_possession: ["pagerank", "xt_per90", "betweenness", "clustering", "actions_per90", "press_out_per90", "press_in_per90"],
  out_of_possession: ["press_out_per90", "press_in_per90", "actions_per90", "pagerank", "betweenness", "clustering", "xt_per90"],
  set_piece: ["actions_per90", "xt_per90", "pagerank", "betweenness", "clustering", "press_out_per90", "press_in_per90"],
};

/** Faz grubuna göre öncelikli metrik sırası (savunmada pres önde). */
export function metricsFor(phase: PhaseGroup): MetricDef[] {
  return ORDER[phase].map((k) => DEFS[k]);
}

export interface TeamRank {
  rank: number; // 1 = takımda en yüksek
  of: number;
  values: number[]; // aynı faz grubundaki takım arkadaşlarının değerleri (oyuncu dahil)
}

export function teamRank(
  team: readonly RoleProfileOut[],
  playerId: string,
  phase: PhaseGroup,
  key: MetricKey,
): TeamRank | null {
  const peers = team.filter((p) => p.phase_group === phase);
  const me = peers.find((p) => p.player_id === playerId);
  if (!me) return null;
  const values = peers.map((p) => p[key]);
  return { rank: values.filter((v) => v > me[key]).length + 1, of: peers.length, values };
}
