import type { PhaseGroup } from "@nf/api-client";
import type { PathId, ScreenId } from "@nf/domain";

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

export function reportHref(teamId: string) {
  return `${teamHref(teamId)}/report`;
}

export function teamMatchesHref(teamId: string) {
  return `${teamHref(teamId)}/matches`;
}

/** Maç raporu; takım verilirse kırıntı o takımın maç listesine döner. */
export function matchHref(matchId: string, teamId?: string | null) {
  const base = `/matches/${encodeURIComponent(matchId)}`;
  return teamId ? `${base}?takim=${encodeURIComponent(teamId)}` : base;
}

/** Takım listesi; lig verilirse o lige süzülmüş (`?lig=`). */
export function teamsHref(competitionId?: string | null) {
  return competitionId ? `/takimlar?lig=${encodeURIComponent(competitionId)}` : "/takimlar";
}

/** Analiz yolu seçili ana sayfa (`/?yol=`). */
export function pathHref(path?: PathId | null) {
  return path ? `/?yol=${path}` : "/";
}

export function glossaryHref(termId?: string) {
  return termId ? `/sozluk#${termId}` : "/sozluk";
}

/**
 * İçerikteki ekran kimliğini adrese çevirir; takım gerektiren ekranlar takım yoksa null döner.
 * Maç raporu belirli bir maç ister: takım bağlamında maç listesine gider.
 */
export function screenHref(screen: ScreenId, ctx: { teamId?: string | null; playerId?: string | null } = {}) {
  const { teamId, playerId } = ctx;
  switch (screen) {
    case "home":
      return "/";
    case "teams":
      return teamsHref();
    case "glossary":
      return glossaryHref();
    case "team":
      return teamId ? teamHref(teamId) : null;
    case "scenario":
      return teamId ? scenarioHref(teamId, playerId ?? undefined) : null;
    case "report":
      return teamId ? reportHref(teamId) : null;
    case "matches":
    case "match":
      return teamId ? teamMatchesHref(teamId) : null;
    case "player":
      return null;
  }
}
