import type { PlayerImpactOut } from "@nf/api-client";
import { formatMinutes, labelName, positionLabel } from "./format";

/**
 * "Yerine kim oynar?" Olası yedek bir kuraldır (önce aynı mevki, sonra sezon dakikası; son 5
 * maçta oynamamış saha oyuncusu dışarıda): Faz 3 / 5e doğrulamasında hocanın gerçek tercihini en
 * iyi bilen taban. Gözlenen yedek oyuncunun gerçekten yok olduğu maçlardan gelir. İkisi yan yana
 * gösterilir; kural "en iyi yedek" değil, "hocanın büyük olasılıkla koyacağı" oyuncudur.
 */
/**
 * Kuralın parametresi (motorun `recent_matches` varsayılanı) ve doğrulaması (Faz 5e, sezon içi
 * backtest, kaleci yoklukları hariç): hocanın gerçek yedeğini ilk sırada / ilk üçte bilme oranı,
 * liglerin olay ağırlıklı ortalaması.
 */
export const REPLACEMENT_RULE = { recentMatches: 5, hit1: 0.53, hit3: 0.87, leagues: 3 } as const;

export interface LikelyReplacement {
  rank: number;
  playerId: string;
  name: string;
  label: string;
  detail: string; // "Orta saha · 1.234 dk"
  samePosition: boolean;
  observedMatches: number; // oyuncu yokken gerçekte ilk 11'e girdiği maç (0 = hiç)
}

export interface ObservedReplacement {
  playerId: string;
  name: string;
  label: string;
  matches: number;
}

export interface ReplacementView {
  likely: LikelyReplacement[];
  observed: ObservedReplacement[];
  absences: number; // yokluk maçı: yedeği belli olanlar + belirlenemeyenler
  observedNote: string;
}

export function replacementView(player: PlayerImpactOut, position: string | null | undefined): ReplacementView | null {
  const r = player.replacement;
  if (!r) return null;
  const seen = new Map(r.observed.map((o) => [o.player_id, o.matches]));
  const resolved = r.observed.reduce((n, o) => n + o.matches, 0);
  const absences = resolved + r.ambiguous;
  return {
    likely: r.likely.map((c, i) => ({
      rank: i + 1,
      playerId: c.player_id,
      name: c.player_name,
      label: labelName(c),
      detail: `${positionLabel(c.position)} · ${formatMinutes(c.minutes)}`,
      samePosition: position != null && c.position === position,
      observedMatches: seen.get(c.player_id) ?? 0,
    })),
    observed: r.observed.map((o) => ({
      playerId: o.player_id,
      name: o.player_name,
      label: labelName(o),
      matches: o.matches,
    })),
    absences,
    observedNote: observedNote(absences, resolved),
  };
}

function observedNote(absences: number, resolved: number): string {
  if (absences === 0) return "Sezon boyunca hiç maç kaçırmadı; gerçek yedek gözlenemedi";
  if (resolved === 0) {
    return `${absences} yokluk maçı; ilk 11'de birden çok değişiklik olduğu için yerine geçen belirlenemedi`;
  }
  return `${absences} yokluk maçı; ${resolved} maçta yerine geçen belli`;
}
