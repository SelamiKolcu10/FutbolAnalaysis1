import type { PhaseGroup, SimilarOut, TeamOut } from "@nf/api-client";
import { labelName } from "./format";
import { countryLabel } from "./league";

/**
 * "Benzer roller": aynı ligde rol profili (bölge payı + pas ağındaki yer) en çok benzeyen
 * oyuncular, normalize SimRank. Tanımlayıcıdır, transfer önerisi değildir (Faz 4/5f transfer
 * backtest'i rastgele düzeyinde). Skor kalibre değil; yalnız sıra gösterilir.
 *
 * Doğrulama (Faz 2, Faz 5h'de yeniden koşuldu): aynı oyuncunun sezonun ilk yarısındaki
 * profiliyle ikinci yarıdaki profili arasında, ilk 10 benzerde kendini bulma oranı (≥ 900 dk,
 * kaleci hariç, üç lig, sorgu ağırlıklı). Üç ligin birleşik havuzunda oran düştüğü için
 * (hücumda 0,56) havuz oyuncunun kendi ligidir.
 */
export const SIMILARITY_CHECK = {
  minMinutes: 900,
  leagues: 3,
  hit10: { in_possession: 0.79, out_of_possession: 0.5, set_piece: 0.69 } as Record<PhaseGroup, number>,
} as const;

export type SimilarityLevel = "iyi" | "orta" | "zayıf";

function levelOf(hit10: number): SimilarityLevel {
  return hit10 >= 0.75 ? "iyi" : hit10 >= 0.6 ? "orta" : "zayıf";
}

export interface SimilarItem {
  rank: number;
  playerId: string;
  teamId: string;
  name: string;
  label: string;
  teamName: string;
}

export interface SimilarView {
  items: SimilarItem[];
  more: number; // sınırın ötesinde kalan sonuç sayısı
  hit10: number;
  level: SimilarityLevel;
}

/**
 * Seçili fazın benzerleri; oyuncu bu fazda uygun değilse (dakika az, kaleci) `null`. Sezon içinde
 * lig değiştiren oyuncunun her ligde ayrı sıralaması vardır: `competitionId` seçili takımın ligi.
 */
export function similarView(
  similar: readonly SimilarOut[] | undefined,
  phase: PhaseGroup,
  teams: readonly TeamOut[],
  limit = 5,
  competitionId?: string,
): SimilarView | null {
  const entry = pickEntry(similar, phase, competitionId);
  if (!entry) return null;
  const teamName = new Map(teams.map((t) => [t.team_id, t.name]));
  const hit10 = SIMILARITY_CHECK.hit10[phase];
  return {
    items: entry.ranking.slice(0, limit).map((r) => toItem(r, teamName)),
    more: Math.max(0, entry.ranking.length - limit),
    hit10,
    level: levelOf(hit10),
  };
}

/**
 * "Diğer liglerde benzer roller" (Faz 5i): üç ligin birleşik havuzunda, oyuncunun kendi ligi
 * dışındaki en benzer oyuncular. Kendi kendini bulma testi bu listeyi doğrudan sınayamaz
 * (oyuncunun öbür yarısı kendi ligindedir); güven havuz büyüklüğüne göre ayarlı isabetten gelir:
 * birleşik havuzda (lig içinin ≈ 3 katı aday) ilk 30'da kendini bulma oranı, lig içi ilk 10 ile
 * aynı eşiklerle. Önceden konan kural (ilk 5'te sorguyla aynı ince mevki payı, lig içi listeden en
 * fazla 0,05 düşük) üç fazda da geçti: `samePosition` diğer ligler, `samePositionOwn` lig içi.
 */
export const OTHER_LEAGUES_CHECK = {
  candidates: 914, // birleşik havuzda ≥ 900 dk, kaleci hariç
  k: 30,
  hitK: { in_possession: 0.78, out_of_possession: 0.51, set_piece: 0.73 } as Record<PhaseGroup, number>,
  samePosition: { in_possession: 0.8, out_of_possession: 0.71, set_piece: 0.74 } as Record<PhaseGroup, number>,
  samePositionOwn: { in_possession: 0.79, out_of_possession: 0.69, set_piece: 0.74 } as Record<PhaseGroup, number>,
} as const;

export interface OtherLeagueItem extends SimilarItem {
  league: string; // Türkçe ülke adı, ülke yoksa lig adı
}

export interface OtherLeaguesView {
  items: OtherLeagueItem[];
  more: number;
  hitK: number;
  level: SimilarityLevel;
  samePosition: number; // ilk 5'te aynı ince mevki payı (diğer ligler)
  samePositionOwn: number; // aynı pay kendi ligindeki listede
}

/**
 * Seçili fazın diğer lig benzerleri; sonuç yoksa `null`. `competitionId`: görüntülenen (dışlanan)
 * lig, yani seçili takımın ligi.
 */
export function otherLeaguesView(
  similar: readonly SimilarOut[] | undefined,
  phase: PhaseGroup,
  teams: readonly TeamOut[],
  limit = 5,
  competitionId?: string,
): OtherLeaguesView | null {
  const entry = pickEntry(similar, phase, competitionId);
  if (!entry) return null;
  const hitK = OTHER_LEAGUES_CHECK.hitK[phase];
  const teamName = new Map(teams.map((t) => [t.team_id, t.name]));
  const league = new Map(
    teams.map((t) => [t.team_id, t.country ? countryLabel(t.country) : t.competition_name]),
  );
  return {
    items: entry.ranking
      .slice(0, limit)
      .map((r) => ({ ...toItem(r, teamName), league: league.get(r.team_id) ?? "" })),
    more: Math.max(0, entry.ranking.length - limit),
    hitK,
    level: levelOf(hitK),
    samePosition: OTHER_LEAGUES_CHECK.samePosition[phase],
    samePositionOwn: OTHER_LEAGUES_CHECK.samePositionOwn[phase],
  };
}

function pickEntry(
  similar: readonly SimilarOut[] | undefined,
  phase: PhaseGroup,
  competitionId: string | undefined,
): SimilarOut | undefined {
  const inPhase = similar?.filter((s) => s.phase_group === phase) ?? [];
  return inPhase.find((s) => s.competition_id === competitionId) ?? inPhase[0];
}

function toItem(r: SimilarOut["ranking"][number], teamName: ReadonlyMap<string, string>): SimilarItem {
  return {
    rank: r.rank,
    playerId: r.player_id,
    teamId: r.team_id,
    name: r.player_name,
    label: labelName(r),
    teamName: teamName.get(r.team_id) ?? r.team_id,
  };
}
