/**
 * Veri hook'ları (TanStack Query). DOM kullanmaz; React Native'de aynen çalışır. İstemci
 * `ApiProvider` ile verilir, böylece testte ve mobilde farklı `fetch`/kök adres kullanılabilir.
 */
import { useQuery } from "@tanstack/react-query";
import { createContext, useContext, type ReactNode } from "react";
import { ApiError, type ApiClient, type PhaseGroup } from "@nf/api-client";

const ApiContext = createContext<ApiClient | null>(null);

export function ApiProvider({ client, children }: { client: ApiClient; children: ReactNode }) {
  return <ApiContext.Provider value={client}>{children}</ApiContext.Provider>;
}

export function useApi(): ApiClient {
  const client = useContext(ApiContext);
  if (!client) throw new Error("useApi, ApiProvider içinde kullanılmalı");
  return client;
}

export const queryKeys = {
  meta: ["meta"] as const,
  teams: ["teams"] as const,
  sources: ["sources"] as const,
  teamProfiles: (teamId: string) => ["teams", teamId, "profiles"] as const,
  playerProfiles: (playerId: string) => ["players", playerId, "profiles"] as const,
  teamImpact: (teamId: string, phaseGroup: PhaseGroup = "in_possession") =>
    ["teams", teamId, "impact", phaseGroup] as const,
  teamReport: (teamId: string) => ["teams", teamId, "report"] as const,
  teamMatches: (teamId: string) => ["teams", teamId, "matches"] as const,
  matchReport: (matchId: string) => ["matches", matchId, "report"] as const,
  playerSimilar: (playerId: string) => ["players", playerId, "similar"] as const,
  playerSimilarOtherLeagues: (playerId: string) => ["players", playerId, "similar", "other-leagues"] as const,
};

/** Sonuçlar toplu işle üretilir; oturum boyunca değişmez kabul edilir. */
const RESULT_STALE_MS = 10 * 60 * 1000;

export function useMeta() {
  const api = useApi();
  return useQuery({ queryKey: queryKeys.meta, queryFn: api.meta, staleTime: Infinity });
}

export function useTeams() {
  const api = useApi();
  return useQuery({ queryKey: queryKeys.teams, queryFn: api.teams, staleTime: RESULT_STALE_MS });
}

/** Veri kaynakları ve lisanslar (altbilgi atfı); sonuçlarla birlikte üretilir. */
export function useSources() {
  const api = useApi();
  return useQuery({ queryKey: queryKeys.sources, queryFn: api.sources, staleTime: RESULT_STALE_MS });
}

/** Tüm faz grupları tek istekte gelir; sekme değişimi ağ isteği gerektirmez. */
export function useTeamProfiles(teamId: string | undefined) {
  const api = useApi();
  return useQuery({
    queryKey: queryKeys.teamProfiles(teamId ?? ""),
    queryFn: () => api.teamProfiles(teamId!),
    enabled: Boolean(teamId),
    staleTime: RESULT_STALE_MS,
  });
}

/** 404 = bu takım için senaryo sonucu yayınlanmamış; yeniden denemek anlamsız. */
export function useTeamImpact(teamId: string | undefined, phaseGroup: PhaseGroup = "in_possession") {
  const api = useApi();
  return useQuery({
    queryKey: queryKeys.teamImpact(teamId ?? "", phaseGroup),
    queryFn: () => api.teamImpact(teamId!, phaseGroup === "in_possession" ? undefined : phaseGroup),
    enabled: Boolean(teamId),
    staleTime: RESULT_STALE_MS,
    retry: (count, error) => !(error instanceof ApiError && error.status === 404) && count < 2,
  });
}

export function usePlayerProfiles(playerId: string | undefined) {
  const api = useApi();
  return useQuery({
    queryKey: queryKeys.playerProfiles(playerId ?? ""),
    queryFn: () => api.playerProfiles(playerId!),
    enabled: Boolean(playerId),
    staleTime: RESULT_STALE_MS,
  });
}

/** Benzer roller; uygun olmayan oyuncu için boş liste döner (404 değil). */
export function usePlayerSimilar(playerId: string | undefined) {
  const api = useApi();
  return useQuery({
    queryKey: queryKeys.playerSimilar(playerId ?? ""),
    queryFn: () => api.playerSimilar(playerId!),
    enabled: Boolean(playerId),
    staleTime: RESULT_STALE_MS,
  });
}

/** Diğer liglerde benzer roller; uygun olmayan oyuncu ya da tek lig için boş liste. */
export function usePlayerSimilarOtherLeagues(playerId: string | undefined) {
  const api = useApi();
  return useQuery({
    queryKey: queryKeys.playerSimilarOtherLeagues(playerId ?? ""),
    queryFn: () => api.playerSimilarOtherLeagues(playerId!),
    enabled: Boolean(playerId),
    staleTime: RESULT_STALE_MS,
  });
}

/** Rakip raporu; 404 = takımın profili yok, yeniden denemek anlamsız. */
export function useTeamReport(teamId: string | undefined) {
  const api = useApi();
  return useQuery({
    queryKey: queryKeys.teamReport(teamId ?? ""),
    queryFn: () => api.teamReport(teamId!),
    enabled: Boolean(teamId),
    staleTime: RESULT_STALE_MS,
    retry: (count, error) => !(error instanceof ApiError && error.status === 404) && count < 2,
  });
}

export function useTeamMatches(teamId: string | undefined) {
  const api = useApi();
  return useQuery({
    queryKey: queryKeys.teamMatches(teamId ?? ""),
    queryFn: () => api.teamMatches(teamId!),
    enabled: Boolean(teamId),
    staleTime: RESULT_STALE_MS,
  });
}

/** 404 = bu maç için rapor yok. */
export function useMatchReport(matchId: string | undefined) {
  const api = useApi();
  return useQuery({
    queryKey: queryKeys.matchReport(matchId ?? ""),
    queryFn: () => api.matchReport(matchId!),
    enabled: Boolean(matchId),
    staleTime: RESULT_STALE_MS,
    retry: (count, error) => !(error instanceof ApiError && error.status === 404) && count < 2,
  });
}
