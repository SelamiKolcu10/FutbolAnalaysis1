import { describe, expect, it, vi } from "vitest";
import { ApiError, createApiClient } from "../src";

function mockFetch(status: number, body: unknown) {
  return vi.fn(async (_url: string, _init?: RequestInit) =>
    new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }),
  );
}

describe("createApiClient", () => {
  it("kiracı başlığını gönderir ve JSON döndürür", async () => {
    const fetch = mockFetch(200, [{ team_id: "wyscout:1", name: "A", competition_id: "c", players: 1 }]);
    const api = createApiClient({ baseUrl: "http://api.test/", tenantId: "public", fetch });
    const teams = await api.teams();
    expect(teams[0]?.name).toBe("A");
    const [url, init] = fetch.mock.calls[0]!;
    expect(url).toBe("http://api.test/v1/teams");
    expect(new Headers(init?.headers).get("X-Tenant-Id")).toBe("public");
  });

  it("yol parçasını kodlar ve faz grubunu sorguya ekler", async () => {
    const fetch = mockFetch(200, []);
    const api = createApiClient({ baseUrl: "", tenantId: "public", fetch });
    await api.teamProfiles("wyscout:1612", "in_possession");
    await api.teamProfiles("wyscout:1612");
    await api.playerProfiles("wyscout:120353");
    await api.teamImpact("wyscout:1612");
    await api.playerSimilar("wyscout:120353");
    await api.playerSimilarOtherLeagues("wyscout:120353");
    expect(fetch.mock.calls.map((c) => c[0])).toEqual([
      "/v1/teams/wyscout%3A1612/profiles?phase_group=in_possession",
      "/v1/teams/wyscout%3A1612/profiles",
      "/v1/players/wyscout%3A120353/profiles",
      "/v1/teams/wyscout%3A1612/impact",
      "/v1/players/wyscout%3A120353/similar",
      "/v1/players/wyscout%3A120353/similar/other-leagues",
    ]);
  });

  it("meta kiracı başlığı olmadan da çalışır", async () => {
    const fetch = mockFetch(200, { pitch: { length: 105, width: 68 }, grid: { columns: 6, rows: 4 }, phase_groups: [] });
    const meta = await createApiClient({ baseUrl: "", tenantId: "public", fetch }).meta();
    expect(meta.grid.columns).toBe(6);
  });

  it("sunucu hatasını ApiError'a çevirir (detay metni korunur)", async () => {
    const api = createApiClient({ baseUrl: "", tenantId: "public", fetch: mockFetch(404, { detail: "oyuncu profili bulunamadı: x" }) });
    const err = await api.playerProfiles("x").catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err).toMatchObject({ status: 404, message: "oyuncu profili bulunamadı: x" });
  });

  it("doğrulama hatası listesini okunur metne çevirir", async () => {
    const body = { detail: [{ loc: ["header", "x-tenant-id"], msg: "Field required" }] };
    const api = createApiClient({ baseUrl: "", tenantId: "public", fetch: mockFetch(422, body) });
    await expect(api.teams()).rejects.toMatchObject({ status: 422, message: "header.x-tenant-id: Field required" });
  });

  it("ağ hatası status 0 ile ApiError olur", async () => {
    const fetch = vi.fn(async () => {
      throw new TypeError("Failed to fetch");
    });
    const api = createApiClient({ baseUrl: "", tenantId: "public", fetch });
    await expect(api.teams()).rejects.toMatchObject({ status: 0 });
  });
});
