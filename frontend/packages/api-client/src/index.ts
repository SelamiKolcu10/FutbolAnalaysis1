/**
 * netfootball API'nin tipli istemcisi. DOM'a bağımlı değildir (yalnızca `fetch`), bu yüzden web ve
 * React Native aynı kodu kullanır. Tipler `openapi.json`'dan üretilir: `pnpm gen:api`.
 */
import type { components } from "./schema";

type Schemas = components["schemas"];
export type TeamOut = Schemas["TeamOut"];
export type MetaOut = Schemas["MetaOut"];
export type RoleProfileOut = Schemas["RoleProfileOut"];
export type PhaseGroup = Schemas["PhaseGroup"];
export type Link = Schemas["Link"];
export type Triangle = Schemas["Triangle"];
export type TeamImpactOut = Schemas["TeamImpactOut"];
export type PlayerImpactOut = Schemas["PlayerImpactOut"];
export type ObservedImpact = Schemas["ObservedImpact"];
export type ReplacementOut = Schemas["ReplacementOut"];
export type ReplacementCandidateOut = Schemas["ReplacementCandidateOut"];
export type ObservedReplacementOut = Schemas["ObservedReplacementOut"];
export type SimilarOut = Schemas["SimilarOut"];
export type SimilarPlayerOut = Schemas["SimilarPlayerOut"];
export type SessionOut = Schemas["SessionOut"];
export type SourcesOut = Schemas["SourcesOut"];
export type TeamReportOut = Schemas["TeamReportOut"];
export type ReportSection = Schemas["ReportSection"];
export type ReportPlayer = Schemas["ReportPlayer"];
export type ReportLink = Schemas["ReportLink"];
export type MatchSummaryOut = Schemas["MatchSummaryOut"];
export type MatchReportOut = Schemas["MatchReportOut"];
export type TeamMatchReportOut = Schemas["TeamMatchReportOut"];
export type IndicatorOut = Schemas["IndicatorOut"];
export type StandoutOut = Schemas["StandoutOut"];
export type DatasetRecord = Schemas["DatasetRecord"];
export type LicenseSummary = Schemas["LicenseSummary"];

export type FetchLike = (url: string, init?: RequestInit) => Promise<Response>;

export interface ApiClientOptions {
  /** Örn. `https://api.netfootball.app` ya da aynı köken için boş dize. */
  baseUrl: string;
  /** Erişim anahtarı (`Authorization: Bearer`); her istekte okunur, oturum değişince istemci
   * yeniden kurulmaz. Kiracı anahtardan çıkar. Anahtar yoksa `null` (yalnızca açık uçlar). */
  getApiKey: () => string | null;
  fetch?: FetchLike;
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

interface ValidationIssue {
  loc?: (string | number)[];
  msg?: string;
}

function detailMessage(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return (detail as ValidationIssue[])
      .map((d) => [d.loc?.join("."), d.msg].filter(Boolean).join(": "))
      .join("; ");
  }
  return `İstek başarısız (HTTP ${status})`;
}

export function createApiClient({ baseUrl, getApiKey, fetch: fetchImpl }: ApiClientOptions) {
  const doFetch: FetchLike = fetchImpl ?? ((url, init) => fetch(url, init));
  const root = baseUrl.replace(/\/+$/, "");

  async function get<T>(
    path: string,
    query?: Record<string, string | undefined>,
    apiKey: string | null = getApiKey(),
  ): Promise<T> {
    const params = new URLSearchParams();
    for (const [k, v] of Object.entries(query ?? {})) if (v !== undefined) params.set(k, v);
    const qs = params.toString();
    const headers: Record<string, string> = { Accept: "application/json" };
    if (apiKey) headers.Authorization = `Bearer ${apiKey}`;
    let res: Response;
    try {
      res = await doFetch(`${root}${path}${qs ? `?${qs}` : ""}`, { headers });
    } catch {
      throw new ApiError(0, "Sunucuya ulaşılamıyor. Bağlantınızı kontrol edip tekrar deneyin.");
    }
    const body: unknown = await res.json().catch(() => null);
    if (!res.ok) throw new ApiError(res.status, detailMessage(body, res.status));
    return body as T;
  }

  const seg = encodeURIComponent;
  return {
    /** Anahtarın kiracısı ve etiketi. Girişte aday anahtar `apiKey` ile doğrulanır; geçersizse 401. */
    me: (apiKey?: string) => get<SessionOut>("/v1/me", undefined, apiKey ?? getApiKey()),
    meta: () => get<MetaOut>("/v1/meta"),
    teams: () => get<TeamOut[]>("/v1/teams"),
    /** Sonuçları üreten veri setleri, lisansları ve sonuçların miras aldığı birleşik kısıtlar. */
    sources: () => get<SourcesOut>("/v1/sources"),
    teamProfiles: (teamId: string, phaseGroup?: PhaseGroup) =>
      get<RoleProfileOut[]>(`/v1/teams/${seg(teamId)}/profiles`, { phase_group: phaseGroup }),
    playerProfiles: (playerId: string) => get<RoleProfileOut[]>(`/v1/players/${seg(playerId)}/profiles`),
    /** "Giderse ne olur?": düzenli oyuncuların simüle ve gözlenen etkisi (yoksa 404). Faz grubu:
     * `in_possession` (varsayılan, pas ağı) | `out_of_possession` (pres zinciri). */
    teamImpact: (teamId: string, phaseGroup?: PhaseGroup) =>
      get<TeamImpactOut>(`/v1/teams/${seg(teamId)}/impact`, { phase_group: phaseGroup }),
    /** Rakip raporu: mevcut sonuçlardan derlenmiş takım özeti (profil yoksa 404). */
    teamReport: (teamId: string) => get<TeamReportOut>(`/v1/teams/${seg(teamId)}/report`),
    /** Takımın maç sonrası raporu olan maçları, yeniden eskiye. */
    teamMatches: (teamId: string) => get<MatchSummaryOut[]>(`/v1/teams/${seg(teamId)}/matches`),
    /** Maç sonrası raporu: iki takımın göstergeleri (yoksa 404). */
    matchReport: (matchId: string) => get<MatchReportOut>(`/v1/matches/${seg(matchId)}/report`),
    /** Benzer roller (kendi liginde, faz grubu başına); uygun olmayan oyuncu için boş liste. */
    playerSimilar: (playerId: string) => get<SimilarOut[]>(`/v1/players/${seg(playerId)}/similar`),
    /** Diğer liglerde benzer roller (birleşik havuz, kendi ligi dışı; `competition_id` = görüntülenen lig). */
    playerSimilarOtherLeagues: (playerId: string) =>
      get<SimilarOut[]>(`/v1/players/${seg(playerId)}/similar/other-leagues`),
  };
}

export type ApiClient = ReturnType<typeof createApiClient>;
