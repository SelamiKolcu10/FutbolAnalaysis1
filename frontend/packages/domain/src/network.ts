import type { PhaseGroup, RoleProfileOut } from "@nf/api-client";
import { labelName } from "./format";
import { playerPoint, type PitchGeometry } from "./pitch";

export interface NetworkNode {
  id: string;
  name: string;
  label: string; // saha etiketi (sağlayıcının kısa adı ya da soyadı)
  position: string | null;
  x: number;
  y: number;
  estimated: boolean; // true: ortalama konum yok, bölge ağırlık merkezi kullanıldı
  pagerank: number;
  profile: RoleProfileOut;
}

export interface NetworkEdge {
  a: string;
  b: string;
  weight: number;
}

export interface PassNetwork {
  nodes: NetworkNode[];
  edges: NetworkEdge[];
  maxWeight: number;
  maxPagerank: number;
  total: number; // süzmeden önceki oyuncu sayısı
}

export interface NetworkOptions {
  /** Yalnızca en çok süre alan N oyuncu (tüm kadro okunaksız bir yumak olur). */
  limit?: number;
  /** Süzmeden bağımsız her zaman gösterilecek oyuncu (seçili oyuncu). */
  include?: string;
}

/**
 * Takımın faz grubundaki pas ağı. Düğüm konumu ortalama temas konumudur (`playerPoint`); kenarlar
 * oyuncuların en güçlü bağlantılarının birleşimidir (ağırlık iki yönün toplamı, simetrik).
 */
export function buildNetwork(
  profiles: readonly RoleProfileOut[],
  g: PitchGeometry,
  phase: PhaseGroup,
  { limit, include }: NetworkOptions = {},
): PassNetwork {
  const all: NetworkNode[] = [];
  for (const p of profiles) {
    if (p.phase_group !== phase) continue;
    const c = playerPoint(p, g);
    if (!c) continue;
    all.push({ id: p.player_id, name: p.player_name, label: labelName(p), position: p.position ?? null, ...c, pagerank: p.pagerank, profile: p });
  }
  let nodes = all;
  if (limit !== undefined && all.length > limit) {
    const keep = new Set(
      [...all].sort((p, q) => q.profile.minutes - p.profile.minutes).slice(0, limit).map((n) => n.id),
    );
    if (include) keep.add(include);
    nodes = all.filter((n) => keep.has(n.id));
  }
  const ids = new Set(nodes.map((n) => n.id));
  const edges = new Map<string, NetworkEdge>();
  for (const n of nodes) {
    for (const link of n.profile.top_links) {
      if (!ids.has(link.player_id) || link.player_id === n.id) continue;
      const [a, b] = [n.id, link.player_id].sort() as [string, string];
      const key = `${a}|${b}`;
      const prev = edges.get(key);
      if (!prev || link.weight > prev.weight) edges.set(key, { a, b, weight: link.weight });
    }
  }
  const edgeList = [...edges.values()].sort((p, q) => p.weight - q.weight);
  return {
    nodes,
    edges: edgeList,
    maxWeight: Math.max(0, ...edgeList.map((e) => e.weight)),
    maxPagerank: Math.max(0, ...nodes.map((n) => n.pagerank)),
    total: all.length,
  };
}

/** Senaryo: oyuncu ağdan çıkarılınca kalan kenarlar ve kesilen (oyuncuya değen) kenarlar. */
export function splitEdges(network: PassNetwork, playerId: string): { kept: NetworkEdge[]; cut: NetworkEdge[] } {
  const kept: NetworkEdge[] = [];
  const cut: NetworkEdge[] = [];
  for (const e of network.edges) (e.a === playerId || e.b === playerId ? cut : kept).push(e);
  return { kept, cut };
}
