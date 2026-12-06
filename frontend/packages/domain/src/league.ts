import type { TeamOut } from "@nf/api-client";

/** Takım listesinden türetilen lig: API ayrı uç sunmaz, istemci `/v1/teams`'i gruplar. */
export interface League {
  competition_id: string;
  name: string; // sağlayıcının lig adı (örn. "German first division")
  country: string | null;
  label: string; // görüntü adı: Türkçe ülke adı, ülke yoksa lig adı
  season: string;
  teams: TeamOut[];
}

const COUNTRIES: Record<string, string> = {
  England: "İngiltere",
  Germany: "Almanya",
  Spain: "İspanya",
  Italy: "İtalya",
  France: "Fransa",
};

export function countryLabel(country: string): string {
  return COUNTRIES[country] ?? country;
}

export function leaguesOf(teams: readonly TeamOut[]): League[] {
  const byId = new Map<string, League>();
  for (const t of teams) {
    let league = byId.get(t.competition_id);
    if (!league) {
      const country = t.country ?? null;
      league = {
        competition_id: t.competition_id,
        name: t.competition_name,
        country,
        label: country ? countryLabel(country) : t.competition_name,
        season: t.season,
        teams: [],
      };
      byId.set(t.competition_id, league);
    }
    league.teams.push(t);
  }
  return [...byId.values()].sort((a, b) => a.label.localeCompare(b.label, "tr-TR"));
}

/** URL'deki lig kimliği; bilinmeyen veya boş → `null` (tüm ligler). */
export function findLeague(leagues: readonly League[], competitionId: string | null): League | null {
  return leagues.find((l) => l.competition_id === competitionId) ?? null;
}
