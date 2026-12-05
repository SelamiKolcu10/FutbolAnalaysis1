import type { PhaseGroup } from "@nf/api-client";

/** Ekranlar arası derin bağlantılar (durum URL'de; paylaşılabilir). */
export function teamHref(teamId: string) {
  return `/teams/${encodeURIComponent(teamId)}`;
}

export function playerHref(playerId: string, teamId: string, phase: PhaseGroup) {
  return `/players/${encodeURIComponent(playerId)}?takim=${encodeURIComponent(teamId)}&faz=${phase}`;
}

export function scenarioHref(teamId: string, playerId?: string) {
  const base = `${teamHref(teamId)}/scenario`;
  return playerId ? `${base}?oyuncu=${encodeURIComponent(playerId)}` : base;
}

/** Takım listesi; lig verilirse o lige süzülmüş (`?lig=`). */
export function teamsHref(competitionId?: string | null) {
  return competitionId ? `/?lig=${encodeURIComponent(competitionId)}` : "/";
}
