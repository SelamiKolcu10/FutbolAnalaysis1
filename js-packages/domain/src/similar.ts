import type { PhaseGroup, SimilarOut, TeamOut } from "@nf/api-client";
import { labelName } from "./format";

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
  const inPhase = similar?.filter((s) => s.phase_group === phase) ?? [];
  const entry = inPhase.find((s) => s.competition_id === competitionId) ?? inPhase[0];
  if (!entry) return null;
  const teamName = new Map(teams.map((t) => [t.team_id, t.name]));
  const hit10 = SIMILARITY_CHECK.hit10[phase];
  return {
    items: entry.ranking.slice(0, limit).map((r) => ({
      rank: r.rank,
      playerId: r.player_id,
      teamId: r.team_id,
      name: r.player_name,
      label: labelName(r),
      teamName: teamName.get(r.team_id) ?? r.team_id,
    })),
    more: Math.max(0, entry.ranking.length - limit),
    hit10,
    level: levelOf(hit10),
  };
}
