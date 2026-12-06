import { ApiError, type ApiClient, type RoleProfileOut } from "@nf/api-client";
import {
  ApiProvider,
  SessionProvider,
  createAppQueryClient,
  createSessionStore,
  memorySessionPersistence,
  type Session,
} from "@nf/domain";
import { QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, useLocation, useRoutes, type Location } from "react-router";
import { afterEach, beforeAll, describe, expect, it } from "vitest";
import { routes } from "../src/app/routes";

beforeAll(() => {
  // jsdom'da olmayan tarayıcı API'leri
  globalThis.ResizeObserver = class {
    observe() {}
    unobserve() {}
    disconnect() {}
  } as unknown as typeof ResizeObserver;
  window.scrollTo = (() => {}) as typeof window.scrollTo;
  window.matchMedia = ((q: string) => ({
    matches: q.includes("min-width"),
    media: q,
    addEventListener() {},
    removeEventListener() {},
  })) as unknown as typeof window.matchMedia;
});
afterEach(cleanup);

const team = (id: string, name: string, competition = "c", country = "England") => ({
  team_id: id,
  name,
  competition_id: competition,
  competition_name: `${country === "England" ? "English" : "German"} first division`,
  country,
  season: "2017/2018",
  players: 2,
});

function prof(id: string, name: string, pagerank: number): RoleProfileOut {
  const share = new Array(24).fill(0);
  share[10] = 1;
  return {
    player_id: id,
    team_id: "t1",
    phase_group: "in_possession",
    position: "MD",
    minutes: 1800,
    actions_per90: 40,
    zone_share: share,
    pagerank,
    hub: 0,
    authority: 0,
    betweenness: 0.1,
    clustering: 0.2,
    top_links: [],
    triangles: [],
    press_out_per90: 1,
    press_in_per90: 1,
    xt_per90: 0.05,
    xt_net_per90: 0.01,
    player_name: name,
    data_version: "d",
    algorithm_version: "1.1.0",
    provenance_key: "k",
  };
}

const SESSION: Session = { apiKey: "nf_dogru", tenantId: "club_a", label: "Kulüp A analist" };

const fake: ApiClient = {
  me: async (key?: string) => {
    if (key === SESSION.apiKey) return { tenant_id: SESSION.tenantId, label: SESSION.label };
    throw new ApiError(401, "erişim anahtarı geçersiz veya iptal edilmiş");
  },
  meta: async () => ({
    pitch: { length: 105, width: 68 },
    grid: { columns: 6, rows: 4 },
    phase_groups: ["in_possession", "out_of_possession", "set_piece"],
  }),
  sources: async () => ({
    datasets: [
      { dataset_id: "w:1", source: "wyscout_open", license_id: "CC-BY-4.0", license_name: "CC BY",
        commercial_use: true, redistribution: true, attribution: "Wyscout açık veri seti — Pappalardo vd. (2019)" },
      { dataset_id: "unknown:g", source: "unknown", license_id: "unknown", license_name: "Lisans etiketi yok",
        commercial_use: false, redistribution: false },
    ],
    summary: {
      commercial_use: false,
      redistribution: false,
      license_ids: ["CC-BY-4.0", "unknown"],
      attributions: ["Wyscout açık veri seti — Pappalardo vd. (2019)"],
    },
  }),
  teams: async () => [
    team("t1", "Liverpool"),
    team("t2", "Manchester City"),
    team("t3", "Bayern München", "g", "Germany"),
  ],
  teamProfiles: async () => [prof("p1", "Mohamed Salah", 0.08), prof("p2", "Jordan Henderson", 0.12)],
  playerProfiles: async (id: string) => {
    if (id === "p1") {
      const p = prof("p1", "Mohamed Salah", 0.08);
      return [p, { ...p, phase_group: "set_piece" }];
    }
    throw new ApiError(404, `oyuncu profili bulunamadı: ${id}`);
  },
  playerSimilar: async (id: string) =>
    id !== "p1"
      ? []
      : [
          {
            player_id: "p1",
            phase_group: "in_possession",
            method: "simrank",
            ranking: [
              { rank: 1, player_id: "p9", team_id: "t2", player_name: "Raheem Sterling",
                player_short_name: "R. Sterling", score: 0.98 },
              { rank: 2, player_id: "p8", team_id: "t1", player_name: "Sadio Mané",
                player_short_name: null, score: 0.97 },
            ],
            data_version: "d",
            algorithm_version: "1.0.0+1.1.0",
            provenance_key: "k",
          },
        ],
  playerSimilarOtherLeagues: async (id: string) =>
    id !== "p1"
      ? []
      : [
          {
            player_id: "p1",
            competition_id: "c",
            phase_group: "in_possession",
            method: "simrank",
            ranking: [
              { rank: 1, player_id: "p7", team_id: "t3", player_name: "Joshua Kimmich",
                player_short_name: "J. Kimmich", score: 0.9 },
            ],
            data_version: "d",
            algorithm_version: "1.0.0+1.1.0",
            provenance_key: "k",
          },
        ],
  teamMatches: async (teamId: string): ReturnType<ApiClient["teamMatches"]> =>
    teamId !== "t1"
      ? []
      : [
          { match_id: "m9", kickoff: "2018-05-13T14:00:00+00:00", opponent_id: "t2", opponent_name: "Brighton", home: true, goals_for: 4, goals_against: 0, notable_count: 1 },
          { match_id: "m8", kickoff: "2018-05-06T15:30:00+00:00", opponent_id: "t3", opponent_name: "Chelsea", home: false, goals_for: 0, goals_against: 1, notable_count: 0 },
        ],
  matchReport: async (matchId: string): ReturnType<ApiClient["matchReport"]> => {
    if (matchId !== "m9") throw new ApiError(404, `maç raporu bulunamadı: ${matchId}`);
    const side = (id: string, name: string, home: boolean, goals: number) => ({
      team_id: id, team_name: name, home, goals_for: goals, goals_against: home ? 0 : 4,
      indicators: [
        { key: "passes", value: home ? 679 : 218, season_mean: home ? 540 : 331, season_sd: 100, z: home ? 1.1 : -1.6, n_matches: 37 },
        { key: "xt", value: 3.31, season_mean: 1.99, season_sd: 0.6, z: 2.14, n_matches: 37 },
      ],
      notable: home ? ["xt"] : ["passes", "xt"],
      standouts: [{ player_id: "p1", player_name: "Mohamed Salah", player_short_name: "M. Salah", xt: 0.32, passes: 15 }],
      hub_player_id: "p2", hub_player_name: "Jordan Henderson",
      windows: [
        { start: 0, end: 15, xt: home ? 0.6 : 0.1, passes: home ? 120 : 40 },
        { start: 90, end: null, xt: 0.05, passes: 10 },
      ],
    });
    return {
      match_id: "m9", competition_id: "c", kickoff: "2018-05-13T14:00:00+00:00",
      home: side("t1", "Liverpool", true, 4), away: side("t2", "Brighton", false, 0),
      data_version: "d", algorithm_version: "1.0.0",
    };
  },
  teamReport: async (teamId: string): ReturnType<ApiClient["teamReport"]> => {
    if (teamId !== "t1") throw new ApiError(404, `takım raporu bulunamadı: ${teamId}`);
    const p = (id: string, name: string, value: number, extra = {}) => ({
      player_id: id, player_name: name, player_short_name: null, position: "FW", value, ...extra,
    });
    return {
      team_id: "t1",
      min_minutes: 900,
      sections: [
        { key: "build_up", metric: "build_up", players: [p("p2", "Jordan Henderson", 0.14), p("p1", "Mohamed Salah", 0.1)] },
        { key: "threat", metric: "threat", players: [p("p1", "Mohamed Salah", 0.41)] },
        { key: "press", metric: "press", players: [] },
        {
          key: "dependency_attack",
          metric: "global_efficiency",
          players: [p("p2", "Jordan Henderson", 0.12, { observed: 0.05, observed_absent: 4, replacement_name: "J. Milner" })],
        },
        { key: "dependency_defence", metric: "pass_volume", players: [p("p1", "Mohamed Salah", 0.3)] },
      ],
      key_link: { source_id: "p1", source_name: "M. Salah", target_id: "p2", target_name: "J. Henderson", passes: 120 },
      data_version: "d",
    };
  },
  teamImpact: async (teamId: string, phaseGroup?: string): ReturnType<ApiClient["teamImpact"]> => {
    if (teamId !== "t1") throw new ApiError(404, `takım etki sonucu bulunamadı: ${teamId}`);
    if (phaseGroup === "out_of_possession") {
      const chain = (v: number) => ({
        player_name: "",
        player_short_name: null,
        simulated: { pass_volume: v },
        observed: null,
        replacement: null,
      });
      return {
        team_id: "t1",
        phase_group: "out_of_possession",
        network: "defensive_chain",
        metrics: ["pass_volume"],
        baseline: { pass_volume: 40 },
        players: [
          { ...chain(0.1), player_id: "p2", player_name: "Jordan Henderson", player_short_name: "J. Henderson" },
          { ...chain(0.4), player_id: "p1", player_name: "Mohamed Salah", player_short_name: "M. Salah" },
        ],
        data_version: "d",
        algorithm_version: "1.1.0",
        replacement_algorithm_version: null,
      };
    }
    const drop = (ge: number) => ({ pass_volume: 0.3, global_efficiency: ge, clustering: 0.01, algebraic_connectivity: 0.05 });
    return {
      team_id: "t1",
      phase_group: "in_possession",
      network: "pass_network",
      metrics: ["pass_volume", "global_efficiency", "clustering", "algebraic_connectivity"],
      baseline: { pass_volume: 500, global_efficiency: 0.5, clustering: 0.4, algebraic_connectivity: 2 },
      players: [
        {
          player_id: "p2",
          player_name: "Jordan Henderson",
          player_short_name: "J. Henderson",
          simulated: drop(0.12),
          observed: null,
          replacement: {
            likely: [
              { player_id: "p3", player_name: "James Milner", player_short_name: "J. Milner", position: "MD", minutes: 1500 },
              { player_id: "p4", player_name: "Divock Origi", player_short_name: null, position: "FW", minutes: 2100 },
            ],
            observed: [{ player_id: "p3", player_name: "James Milner", player_short_name: "J. Milner", matches: 2 }],
            ambiguous: 1,
          },
        },
        {
          player_id: "p1",
          player_name: "Mohamed Salah",
          player_short_name: "M. Salah",
          simulated: drop(0.04),
          observed: { n_absent: 4, n_present: 30, effect: drop(0.02) },
        },
      ],
      data_version: "d",
      algorithm_version: "1.0.0",
      replacement_algorithm_version: "1.0.0",
    };
  },
};

// Bildirimsel yönlendirici: jsdom'un AbortSignal'i Node'un Request'iyle uyuşmadığından veri
// yönlendiricisi testte gezinemiyor; rotalar aynı.
const current: { location?: Location } = {};
function App() {
  current.location = useLocation();
  return useRoutes(routes);
}

function renderAt(path: string, { session = SESSION as Session | null, client = fake } = {}) {
  const store = createSessionStore(memorySessionPersistence(session));
  const qc = createAppQueryClient(store, { retry: false });
  render(
    <SessionProvider store={store}>
      <QueryClientProvider client={qc}>
        <ApiProvider client={client}>
          <MemoryRouter initialEntries={[path]}>
            <App />
          </MemoryRouter>
        </ApiProvider>
      </QueryClientProvider>
    </SessionProvider>,
  );
  return { search: () => current.location?.search ?? "", path: () => current.location?.pathname ?? "", store };
}

describe("veri kaynakları", () => {
  it("oturumda altbilgi kiracının kaynak atfını ve ticari kısıtı gösterir", async () => {
    renderAt("/takimlar");
    expect(await screen.findByText(/Pappalardo vd\. \(2019\)/)).toBeTruthy();
    expect(screen.getByText(/lisans etiketi eksik/)).toBeTruthy();
  });

  it("oturum yokken genel açık veri atfı", () => {
    renderAt("/takimlar", { session: null });
    expect(screen.getByText(/CC BY 4\.0/)).toBeTruthy();
  });
});

describe("giriş", () => {
  it("oturum yokken giriş ekranı; yanlış anahtar hata verir, doğrusu derin bağlantıyı açar", async () => {
    const { store } = renderAt("/takimlar?lig=c", { session: null });
    expect(screen.getByRole("heading", { name: "Giriş" })).toBeTruthy();
    expect(screen.queryByRole("navigation", { name: "Ana menü" })).toBeNull();
    const input = screen.getByLabelText("Erişim anahtarı");
    fireEvent.click(screen.getByRole("button", { name: /Giriş yap/ }));
    expect((await screen.findByRole("alert")).textContent).toContain("Erişim anahtarını girin.");
    fireEvent.change(input, { target: { value: "nf_yanlis" } });
    fireEvent.click(screen.getByRole("button", { name: /Giriş yap/ }));
    await waitFor(() =>
      expect(screen.getByRole("alert").textContent).toContain("Anahtar geçersiz veya iptal edilmiş."),
    );
    expect(input.getAttribute("aria-invalid")).toBe("true");
    fireEvent.change(input, { target: { value: "  nf_dogru " } });
    fireEvent.click(screen.getByRole("button", { name: /Giriş yap/ }));
    expect(await screen.findByText("Liverpool")).toBeTruthy();
    expect(screen.getByText("Kulüp A analist")).toBeTruthy();
    expect(store.get()).toEqual(SESSION);
  });

  it("çıkış giriş ekranına döner", async () => {
    renderAt("/takimlar");
    expect(await screen.findByText("Liverpool")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Çıkış yap" }));
    expect(screen.getByRole("heading", { name: "Giriş" })).toBeTruthy();
    expect(screen.queryByText("Liverpool")).toBeNull();
  });

  it("anahtar iptal edilince (401) oturum kapanır", async () => {
    const revoked: ApiClient = {
      ...fake,
      teams: async () => {
        throw new ApiError(401, "erişim anahtarı geçersiz veya iptal edilmiş");
      },
    };
    const { store } = renderAt("/takimlar", { client: revoked });
    expect(await screen.findByRole("heading", { name: "Giriş" })).toBeTruthy();
    expect(store.get()).toBeNull();
  });
});

describe("web paneli", () => {
  it("takımları listeler ve Türkçe harf farkına rağmen arar", async () => {
    renderAt("/takimlar?lig=c");
    expect(await screen.findByText("Liverpool")).toBeTruthy();
    expect(screen.getByText("English first division · 2017/2018")).toBeTruthy();
    fireEvent.change(screen.getByLabelText("Takım ara"), { target: { value: "CITY" } });
    expect(screen.queryByText("Liverpool")).toBeNull();
    expect(screen.getByText("Manchester City")).toBeTruthy();
  });

  it("tüm ligler varsayılan: lig başlıklı gruplar; arama ligler arası", async () => {
    renderAt("/takimlar");
    expect(await screen.findByRole("heading", { name: /Almanya/ })).toBeTruthy();
    expect(screen.getByRole("heading", { name: /İngiltere/ })).toBeTruthy();
    expect(screen.getByRole("tab", { name: "Tüm ligler" }).getAttribute("aria-selected")).toBe("true");
    fireEvent.change(screen.getByLabelText("Takım ara"), { target: { value: "bayern" } });
    expect(screen.getByText("Bayern München")).toBeTruthy();
    expect(screen.queryByText("Liverpool")).toBeNull();
    // eşleşmesi kalmayan ligin başlığı gizlenir
    expect(screen.queryByRole("heading", { name: /İngiltere/ })).toBeNull();
  });

  it("lig seçimi URL'ye yazılır ve listeyi o lige daraltır", async () => {
    const router = renderAt("/takimlar");
    fireEvent.click(await screen.findByRole("tab", { name: "Almanya" }));
    expect(router.search()).toContain("lig=g");
    expect(screen.getByText("Bayern München")).toBeTruthy();
    expect(screen.queryByText("Liverpool")).toBeNull();
    expect(screen.getByText("German first division · 2017/2018")).toBeTruthy();
    fireEvent.click(screen.getByRole("tab", { name: "Tüm ligler" }));
    expect(router.search()).not.toContain("lig=");
  });

  it("takım sayfasındaki Takımlar kırıntısı takımın ligine döner", async () => {
    renderAt("/teams/t3");
    await screen.findByRole("heading", { name: "Bayern München" });
    const crumbs = screen.getByRole("navigation", { name: "Sayfa yolu" });
    expect(within(crumbs).getByRole("link", { name: "Takımlar" }).getAttribute("href")).toBe("/takimlar?lig=g");
  });

  it("takım sayfası kadroyu PageRank sırasıyla gösterir; seçim URL'ye yazılır", async () => {
    const router = renderAt("/teams/t1");
    expect(await screen.findByRole("heading", { name: "Liverpool" })).toBeTruthy();
    const items = within(document.querySelector("ol.roster") as HTMLElement).getAllByRole("listitem");
    expect(items[0]?.textContent).toContain("Jordan Henderson");
    fireEvent.click(within(items[1]!).getByRole("button"));
    expect(router.search()).toContain("oyuncu=p1");
    expect(await screen.findByRole("link", { name: /Rol kartını aç/ })).toBeTruthy();
  });

  it("faz sekmesi değişince URL güncellenir", async () => {
    const router = renderAt("/teams/t1");
    fireEvent.click(await screen.findByRole("tab", { name: "Savunma" }));
    expect(router.search()).toContain("faz=out_of_possession");
    expect(await screen.findByText("Savunma fazında profil yok")).toBeTruthy();
  });

  it("senaryo: varsayılan ölçütte en büyük yapısal düşüş seçili gelir, iki etki yan yana", async () => {
    renderAt("/teams/t1/scenario");
    expect(await screen.findByRole("heading", { name: "Giderse ne olur?" })).toBeTruthy();
    const items = within(document.querySelector("ol.roster") as HTMLElement).getAllByRole("listitem");
    expect(items[0]?.textContent).toContain("Jordan Henderson");
    expect(items[0]?.textContent).toContain("−%12");
    const card = screen.getByRole("region", { name: /Jordan Henderson giderse/ });
    expect(within(card).getByText(/Yeterli yokluk maçı yok \(en az 3 yokken ve 3 varken\)/)).toBeTruthy();
  });

  it("senaryo: oyuncu ve ölçüt seçimi URL'ye yazılır; gözlenen etki maç sayısıyla", async () => {
    const router = renderAt("/teams/t1/scenario");
    fireEvent.change(await screen.findByLabelText("Ölçüt"), { target: { value: "pass_volume" } });
    expect(router.search()).toContain("metrik=pass_volume");
    const items = within(document.querySelector("ol.roster") as HTMLElement).getAllByRole("listitem");
    fireEvent.click(within(items[1]!).getByRole("button"));
    expect(router.search()).toContain("oyuncu=p1");
    const card = await screen.findByRole("region", { name: /Mohamed Salah giderse/ });
    expect(within(card).getByText(/4 maç yokken, 30 maç varken/)).toBeTruthy();
  });

  it("senaryo: yerine kim oynar — olası yedek sırayla, gerçekte oynadığı maçla; yedeği olmayan satırda bölüm yok", async () => {
    const router = renderAt("/teams/t1/scenario");
    const card = await screen.findByRole("region", { name: /Jordan Henderson giderse/ });
    const section = within(card).getByRole("region", { name: "Yerine kim oynar?" });
    const items = within(section).getAllByRole("listitem");
    expect(items[0]?.textContent).toContain("J. Milner");
    expect(items[0]?.textContent).toContain("Orta saha · 1.500 dk");
    expect(items[0]?.textContent).toContain("Gerçekte 2 maç");
    expect(items[1]?.textContent).toContain("Origi");
    expect(items[1]?.textContent).not.toContain("Gerçekte");
    expect(within(items[0]!).getByRole("link").getAttribute("href")).toBe("/players/p3?takim=t1&faz=in_possession");
    expect(within(section).getByText("3 yokluk maçı; 2 maçta yerine geçen belli")).toBeTruthy();

    const roster = within(document.querySelector("ol.roster") as HTMLElement).getAllByRole("listitem");
    fireEvent.click(within(roster[1]!).getByRole("button"));
    expect(router.search()).toContain("oyuncu=p1");
    const salah = await screen.findByRole("region", { name: /Mohamed Salah giderse/ });
    expect(within(salah).queryByRole("region", { name: "Yerine kim oynar?" })).toBeNull();
  });

  it("senaryo: savunma görünümü pres zinciriyle; URL'ye yazılır, kopan bağlantı vurgusu yok", async () => {
    const router = renderAt("/teams/t1/scenario?metrik=global_efficiency");
    fireEvent.click(await screen.findByRole("tab", { name: "Savunma" }));
    expect(router.search()).toContain("faz=savunma");
    expect(router.search()).not.toContain("metrik=");
    const items = await waitFor(() => {
      const list = within(document.querySelector("ol.roster") as HTMLElement).getAllByRole("listitem");
      expect(list[0]?.textContent).toContain("Mohamed Salah");
      return list;
    });
    expect(items[0]?.textContent).toContain("−%40");
    const select = screen.getByLabelText("Ölçüt") as HTMLSelectElement;
    expect(select.options[0]?.textContent).toBe("Pres zinciri");
    expect(screen.getByRole("tab", { name: "Savunma" }).getAttribute("aria-selected")).toBe("true");
    expect(screen.queryByText(/bağlantı kopar/)).toBeNull();
    expect(screen.getByText("Sezonda 40 pres zinciri")).toBeTruthy();
    expect(document.querySelector(".provenance")?.textContent).toContain("pres zinciri ağından");
  });

  it("rakip raporu: bölümler sırayla, biçimli değerler, bağımlılık notu, en güçlü bağlantı", async () => {
    renderAt("/teams/t1/report");
    expect(await screen.findByRole("heading", { name: "Oyunu kuranlar" })).toBeTruthy();
    const build = screen.getByRole("region", { name: "Oyunu kuranlar" });
    expect(within(build).getAllByRole("listitem")[0]?.textContent).toContain("%14");
    const attack = screen.getByRole("region", { name: "Hücumda bağımlılık" });
    expect(attack.textContent).toContain("−%12");
    expect(attack.textContent).toContain("Gerçekte −%5 (4 maç yokken) · Olası yedek: J. Milner");
    expect(screen.getByRole("region", { name: "Baskıyı başlatanlar" }).textContent).toContain("sonuç yok");
    expect(screen.getByText(/sezonda 120 başarılı pas/)).toBeTruthy();
    const link = within(screen.getByRole("region", { name: "Preste bağımlılık" })).getByRole("link");
    expect(link.getAttribute("href")).toBe("/players/p1?takim=t1&faz=out_of_possession");
  });

  it("rakip raporu olmayan takım için boş durum; takım sayfasından bağlantı", async () => {
    renderAt("/teams/t2/report");
    expect(await screen.findByText("Bu takım için rapor yok")).toBeTruthy();
    cleanup();
    renderAt("/teams/t1");
    const links = await screen.findAllByRole("link", { name: /Rakip raporu/ });
    expect(links.map((l) => l.getAttribute("href"))).toContain("/teams/t1/report");
  });

  it("maçlar: yeniden eskiye, sonuç etiketi, dikkat çeken sayısı; rapora bağlantı", async () => {
    renderAt("/teams/t1/matches");
    const rows = await screen.findAllByRole("link", { name: /Brighton|Chelsea/ });
    expect(rows[0]?.textContent).toMatch(/4–0.*Galibiyet/);
    expect(rows[0]?.textContent).toContain("1 dikkat çeken");
    expect(rows[1]?.textContent).toMatch(/0–1.*Mağlubiyet/);
    expect(rows[0]?.getAttribute("href")).toBe("/matches/m9?takim=t1");
  });

  it("maç raporu: iki taraf, z işaretli, dikkat rozeti, öne çıkanlar", async () => {
    renderAt("/matches/m9?takim=t1");
    const home = await screen.findByRole("region", { name: "Liverpool" });
    const away = screen.getByRole("region", { name: "Brighton" });
    expect(within(home).getByRole("row", { name: /xT katkısı/ }).textContent).toContain("+2,1");
    expect(within(home).getAllByText("dikkat")).toHaveLength(1);
    expect(within(away).getAllByText("dikkat")).toHaveLength(2);
    expect(within(away).getByRole("row", { name: /Başarılı pas/ }).textContent).toContain("−1,6");
    expect(home.textContent).toContain("M. Salah");
    expect(home.textContent).toContain("Pas ağının merkezi: Jordan Henderson");
    expect(screen.getByRole("heading", { level: 1 }).textContent).toContain("4–0");
    const flow = screen.getByRole("region", { name: "Maç içi akış" });
    const rows = within(flow).getAllByRole("row");
    expect(rows[1]?.textContent).toContain("0–15");
    expect(rows[1]?.querySelector(".is-lead")?.textContent).toBe("0,60");
    expect(rows[2]?.textContent).toContain("90+");
    expect(rows[2]?.textContent).toContain("10 / 10");
  });

  it("raporu olmayan maç için boş durum", async () => {
    renderAt("/matches/m1");
    expect(await screen.findByText("Bu maç için rapor yok")).toBeTruthy();
  });

  it("senaryo sonucu olmayan takım için boş durum", async () => {
    renderAt("/teams/t2/scenario");
    expect(await screen.findByText("Bu takım için senaryo yok")).toBeTruthy();
  });

  it("takım sayfasından senaryoya bağlantı", async () => {
    renderAt("/teams/t1?oyuncu=p1");
    const links = await screen.findAllByRole("link", { name: /Giderse ne olur/ });
    expect(links.map((l) => l.getAttribute("href"))).toContain("/teams/t1/scenario?oyuncu=p1");
  });

  it("oyuncu sayfası: benzer roller takım adıyla, sınırlı güven notuyla; rol kartına bağlantı", async () => {
    renderAt("/players/p1?takim=t1&faz=in_possession");
    const section = await screen.findByRole("region", { name: "Benzer roller" });
    const items = await within(section).findAllByRole("listitem");
    expect(items[0]?.textContent).toContain("R. Sterling");
    expect(items[0]?.textContent).toContain("Manchester City");
    expect(within(items[0]!).getByRole("link").getAttribute("href")).toBe("/players/p9?takim=t2&faz=in_possession");
    expect(section.textContent).toContain("transfer önerisi değildir");
    expect(section.textContent).toContain("%79");
  });

  it("oyuncu sayfası: diğer liglerde benzer roller takım ve ülkeyle, kendi güven notuyla", async () => {
    renderAt("/players/p1?takim=t1&faz=in_possession");
    const group = await screen.findByRole("region", { name: "Diğer liglerde" });
    const [item] = await within(group).findAllByRole("listitem");
    expect(item?.textContent).toContain("J. Kimmich");
    expect(item?.textContent).toContain("Bayern München · Almanya");
    expect(within(item!).getByRole("link").getAttribute("href")).toBe("/players/p7?takim=t3&faz=in_possession");
    expect(group.textContent).toContain("ilk 30");
    expect(within(group).getByText(/Güven:/).textContent).toBe("Güven: iyi");
    // kendi ligindeki liste ayrı grup
    const own = screen.getByRole("region", { name: "Kendi liginde" });
    expect(within(own).queryByText(/Kimmich/)).toBeNull();
  });

  it("oyuncu sayfası: fazda benzerlik sonucu yoksa nedenini söyler", async () => {
    renderAt("/players/p1?takim=t1&faz=set_piece");
    expect(await screen.findByText(/en az 900 dakika/)).toBeTruthy();
  });

  it("bilinmeyen oyuncu için bulunamadı durumu gösterir", async () => {
    renderAt("/players/x");
    expect(await screen.findByText("Bulunamadı")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /Tekrar dene/ })).toBeNull();
  });
});

describe("yönlendirme (Faz 9)", () => {
  afterEach(() => window.localStorage.clear());

  it("ana sayfa: yol seç → takım seç → yolun ekranı", async () => {
    const router = renderAt("/");
    expect(await screen.findByRole("heading", { name: "Bugün neyi analiz ediyorsun?" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Maçı incele/ }));
    expect(router.search()).toContain("yol=mac");
    const picker = await screen.findByRole("region", { name: /Maçı incele: hangi takım/ });
    fireEvent.click(within(picker).getByRole("link", { name: /Liverpool/ }));
    expect(router.path()).toBe("/teams/t1/matches");
  });

  it("ana sayfa: ?yol= derin bağlantısı seçili yolla açılır; yolsuz doğrudan takım ızgarası", async () => {
    renderAt("/?yol=rakip");
    const picker = await screen.findByRole("region", { name: /Rakibi tanı: hangi takım/ });
    expect(within(picker).getByRole("link", { name: /Bayern/ }).getAttribute("href")).toBe("/teams/t3/report");
    expect(screen.getByRole("button", { name: /Rakibi tanı/ }).getAttribute("aria-pressed")).toBe("true");
    cleanup();
    renderAt("/");
    const direct = await screen.findByRole("region", { name: "Ya da doğrudan takıma git" });
    expect(within(direct).getByRole("link", { name: /Liverpool/ }).getAttribute("href")).toBe("/teams/t1");
  });

  it("rehber kutusu: sıradaki adım takıma göre; gizlenince kalıcı", async () => {
    renderAt("/teams/t1");
    const guide = await screen.findByRole("region", { name: "Bu ekran ne söylüyor?" });
    const next = within(guide).getByRole("navigation", { name: "Sıradaki adım" });
    expect(within(next).getByRole("link", { name: /Maçlar/ }).getAttribute("href")).toBe("/teams/t1/matches");
    fireEvent.click(within(guide).getByRole("button", { name: "Rehberi gizle" }));
    expect(screen.queryByRole("region", { name: "Bu ekran ne söylüyor?" })).toBeNull();
    cleanup();
    renderAt("/teams/t1");
    expect(await screen.findByRole("button", { name: /Bu ekran nasıl okunur/ })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Bu ekran nasıl okunur/ }));
    expect(screen.getByRole("region", { name: "Bu ekran ne söylüyor?" })).toBeTruthy();
  });

  it("terim: dokununca tanım açılır, Esc kapatır, sözlüğe bağlanır", async () => {
    renderAt("/teams/t1");
    const guide = await screen.findByRole("region", { name: "Bu ekran ne söylüyor?" });
    const term = within(guide).getByRole("button", { name: "oyun kurmadaki ağırlık" });
    fireEvent.click(term);
    expect(term.getAttribute("aria-expanded")).toBe("true");
    const note = screen.getByRole("note");
    expect(note.textContent).toContain("PageRank");
    expect(within(note).getByRole("link", { name: "Sözlükte aç" }).getAttribute("href")).toBe("/sozluk#pagerank");
    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("note")).toBeNull();
  });

  it("sözlük sayfası tüm terimleri listeler", async () => {
    renderAt("/sozluk");
    expect(screen.getByRole("heading", { name: "Sözlük" })).toBeTruthy();
    expect(screen.getByText("xT (beklenen tehdit)")).toBeTruthy();
    expect(document.getElementById("press-chain")).toBeTruthy();
  });
});
