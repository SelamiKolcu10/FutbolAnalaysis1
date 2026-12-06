import { describe, expect, it, vi } from "vitest";
import { ApiError, createApiClient } from "../src";

function mockFetch(status: number, body: unknown) {
  return vi.fn(async (_url: string, _init?: RequestInit) =>
    new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }),
  );
}

describe("createApiClient", () => {
  it("erişim anahtarını Bearer olarak gönderir ve JSON döndürür", async () => {
    const fetch = mockFetch(200, [{ team_id: "wyscout:1", name: "A", competition_id: "c", players: 1 }]);
    const api = createApiClient({ baseUrl: "http://api.test/", getApiKey: () => "nf_a", fetch });
    const teams = await api.teams();
    expect(teams[0]?.name).toBe("A");
    const [url, init] = fetch.mock.calls[0]!;
    expect(url).toBe("http://api.test/v1/teams");
    const headers = new Headers(init?.headers);
    expect(headers.get("Authorization")).toBe("Bearer nf_a");
    expect(headers.has("X-Tenant-Id")).toBe(false);
  });

  it("anahtarı her istekte yeniden okur; yoksa başlık göndermez", async () => {
    const fetch = mockFetch(200, []);
    let key: string | null = null;
    const api = createApiClient({ baseUrl: "", getApiKey: () => key, fetch });
    await api.teams();
    key = "nf_b";
    await api.teams();
    const auth = fetch.mock.calls.map((c) => new Headers(c[1]?.headers).get("Authorization"));
    expect(auth).toEqual([null, "Bearer nf_b"]);
  });

  it("me, verilen aday anahtarla doğrular (oturumdaki anahtarı değil)", async () => {
    const fetch = mockFetch(200, { tenant_id: "club_a", label: "A analist" });
    const api = createApiClient({ baseUrl: "", getApiKey: () => "nf_eski", fetch });
    expect(await api.me("nf_aday")).toEqual({ tenant_id: "club_a", label: "A analist" });
    const [url, init] = fetch.mock.calls[0]!;
    expect(url).toBe("/v1/me");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer nf_aday");
  });

  it("yol parçasını kodlar ve faz grubunu sorguya ekler", async () => {
    const fetch = mockFetch(200, []);
    const api = createApiClient({ baseUrl: "", getApiKey: () => "nf_a", fetch });
    await api.teamProfiles("wyscout:1612", "in_possession");
    await api.teamProfiles("wyscout:1612");
    await api.playerProfiles("wyscout:120353");
    await api.teamImpact("wyscout:1612");
    await api.teamImpact("wyscout:1612", "out_of_possession");
    await api.teamReport("wyscout:1612");
    await api.teamMatches("wyscout:1612");
    await api.matchReport("wyscout:2500092");
    await api.playerSimilar("wyscout:120353");
    await api.playerSimilarOtherLeagues("wyscout:120353");
    await api.sources();
    expect(fetch.mock.calls.map((c) => c[0])).toEqual([
      "/v1/teams/wyscout%3A1612/profiles?phase_group=in_possession",
      "/v1/teams/wyscout%3A1612/profiles",
      "/v1/players/wyscout%3A120353/profiles",
      "/v1/teams/wyscout%3A1612/impact",
      "/v1/teams/wyscout%3A1612/impact?phase_group=out_of_possession",
      "/v1/teams/wyscout%3A1612/report",
      "/v1/teams/wyscout%3A1612/matches",
      "/v1/matches/wyscout%3A2500092/report",
      "/v1/players/wyscout%3A120353/similar",
      "/v1/players/wyscout%3A120353/similar/other-leagues",
      "/v1/sources",
    ]);
  });

  it("meta anahtarsız da çalışır", async () => {
    const fetch = mockFetch(200, { pitch: { length: 105, width: 68 }, grid: { columns: 6, rows: 4 }, phase_groups: [] });
    const meta = await createApiClient({ baseUrl: "", getApiKey: () => null, fetch }).meta();
    expect(meta.grid.columns).toBe(6);
  });

  it("sunucu hatasını ApiError'a çevirir (detay metni korunur)", async () => {
    const api = createApiClient({ baseUrl: "", getApiKey: () => "nf_a", fetch: mockFetch(404, { detail: "oyuncu profili bulunamadı: x" }) });
    const err = await api.playerProfiles("x").catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err).toMatchObject({ status: 404, message: "oyuncu profili bulunamadı: x" });
  });

  it("doğrulama hatası listesini okunur metne çevirir", async () => {
    const body = { detail: [{ loc: ["query", "phase_group"], msg: "Input should be valid" }] };
    const api = createApiClient({ baseUrl: "", getApiKey: () => "nf_a", fetch: mockFetch(422, body) });
    await expect(api.teams()).rejects.toMatchObject({ status: 422, message: "query.phase_group: Input should be valid" });
  });

  it("ağ hatası status 0 ile ApiError olur", async () => {
    const fetch = vi.fn(async () => {
      throw new TypeError("Failed to fetch");
    });
    const api = createApiClient({ baseUrl: "", getApiKey: () => "nf_a", fetch });
    await expect(api.teams()).rejects.toMatchObject({ status: 0 });
  });
});
