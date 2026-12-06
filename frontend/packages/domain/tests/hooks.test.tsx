// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import { ApiError, type ApiClient } from "@nf/api-client";
import { ApiProvider, usePlayerProfiles, useTeams } from "../src";

function wrapper(client: Partial<ApiClient>) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={qc}>
      <ApiProvider client={client as ApiClient}>{children}</ApiProvider>
    </QueryClientProvider>
  );
}

describe("hook'lar", () => {
  it("useTeams istemciden veri getirir", async () => {
    const teams = vi.fn(async () => [
      { team_id: "t", name: "A", competition_id: "c", competition_name: "L", season: "s", players: 1 },
    ]);
    const { result } = renderHook(() => useTeams(), { wrapper: wrapper({ teams }) });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.[0]?.name).toBe("A");
  });

  it("kimlik yokken istek atmaz; hata ApiError olarak gelir", async () => {
    const playerProfiles = vi.fn(async () => {
      throw new ApiError(404, "yok");
    });
    const idle = renderHook(() => usePlayerProfiles(undefined), { wrapper: wrapper({ playerProfiles }) });
    expect(idle.result.current.fetchStatus).toBe("idle");
    const { result } = renderHook(() => usePlayerProfiles("p"), { wrapper: wrapper({ playerProfiles }) });
    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(result.current.error).toMatchObject({ status: 404 });
    expect(playerProfiles).toHaveBeenCalledTimes(1);
  });
});
