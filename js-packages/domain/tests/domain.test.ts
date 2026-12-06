import { describe, expect, it } from "vitest";
import type { PlayerImpactOut, RoleProfileOut, TeamImpactOut } from "@nf/api-client";
import {
  DEFAULT_IMPACT_METRIC,
  barGeometry,
  buildNetwork,
  changeDomain,
  centroid,
  formatChange,
  defaultImpactMetric,
  impactMetric,
  impactMetrics,
  impactViewParam,
  impactViewPhase,
  parseImpactView,
  isImpactMetric,
  observedSummary,
  rankImpacts,
  splitEdges,
  formatMinutes,
  formatNumber,
  geometry,
  labelName,
  metricsFor,
  phaseLabel,
  positionLabel,
  shortName,
  teamRank,
  zoneName,
  zones,
} from "../src";

const G = geometry({
  pitch: { length: 105, width: 68 },
  grid: { columns: 6, rows: 4 },
  phase_groups: ["in_possession", "out_of_possession", "set_piece"],
});

function profile(id: string, over: Partial<RoleProfileOut> = {}): RoleProfileOut {
  const share = new Array(24).fill(0);
  share[0] = 1; // z0_0
  return {
    player_id: id,
    team_id: "t",
    phase_group: "in_possession",
    position: "MD",
    minutes: 900,
    actions_per90: 50,
    zone_share: share,
    pagerank: 0.1,
    hub: 0,
    authority: 0,
    betweenness: 0,
    clustering: 0,
    top_links: [],
    triangles: [],
    press_out_per90: 0,
    press_in_per90: 0,
    xt_per90: 0,
    xt_net_per90: 0,
    player_name: id.toUpperCase(),
    data_version: "d",
    algorithm_version: "a",
    provenance_key: "k",
    ...over,
  };
}

describe("saha geometrisi", () => {
  it("bölgeler API sırasıyla: sütun dış, satır iç döngü", () => {
    const z = zones(G);
    expect(z).toHaveLength(24);
    expect(z.slice(0, 2).map((q) => q.id)).toEqual(["z0_0", "z0_1"]);
    expect(z[4]?.id).toBe("z1_0");
    expect(z[0]).toMatchObject({ x0: 0, y0: 0, x1: 17.5, y1: 17, cx: 8.75, cy: 8.5 });
  });

  it("ağırlık merkezi bölge paylarının ağırlıklı ortalaması", () => {
    const share = new Array(24).fill(0);
    share[0] = 0.5; // z0_0 merkezi (8.75, 8.5)
    share[23] = 0.5; // z5_3 merkezi (96.25, 59.5)
    expect(centroid(share, G)).toEqual({ x: 52.5, y: 34 });
  });

  it("bölge adı üçte bir ve koridoru söyler", () => {
    const z = zones(G);
    // SPADL: y = 0 hücum eden takımın sağ taç çizgisi
    expect(zoneName(z[0]!, G)).toBe("Savunma üçte biri · sağ kanat");
    expect(zoneName(z[23]!, G)).toBe("Hücum üçte biri · sol kanat");
    expect(zoneName(z[9]!, G)).toBe("Orta üçte bir · sağ iç koridor"); // z2_1
  });

  it("payı olmayan oyuncunun merkezi yok", () => {
    expect(centroid(new Array(24).fill(0), G)).toBeNull();
  });
});

describe("pas ağı", () => {
  const ps = [
    profile("a", { pagerank: 0.3, top_links: [{ player_id: "b", weight: 10 }, { player_id: "c", weight: 4 }] }),
    profile("b", { pagerank: 0.2, top_links: [{ player_id: "a", weight: 10 }, { player_id: "x", weight: 9 }] }),
    profile("c", { pagerank: 0.1, phase_group: "out_of_possession", top_links: [] }),
  ];

  it("faz grubuna göre süzer, kenarları tekilleştirir, ağı dışındaki uçları atar", () => {
    const net = buildNetwork(ps, G, "in_possession");
    expect(net.nodes.map((n) => n.id)).toEqual(["a", "b"]);
    expect(net.edges).toEqual([{ a: "a", b: "b", weight: 10 }]);
    expect(net.maxWeight).toBe(10);
    expect(net.maxPagerank).toBe(0.3);
    expect(net.total).toBe(2);
  });

  it("düğüm ortalama temas konumunda; yoksa bölge ağırlık merkezine düşer", () => {
    const net = buildNetwork(
      [profile("a", { avg_x: 40, avg_y: 20 }), profile("b", { avg_x: null, avg_y: null })],
      G,
      "in_possession",
    );
    expect(net.nodes.map((n) => [n.x, n.y, n.estimated])).toEqual([
      [40, 20, false],
      [105 / 12, 68 / 8, true], // z0_0 merkezi
    ]);
  });

  it("oyuncu çıkarılınca bağlantıları kesilen ve kalan kenarlar ayrılır", () => {
    const net = buildNetwork(
      [
        profile("a", { top_links: [{ player_id: "b", weight: 10 }, { player_id: "c", weight: 3 }] }),
        profile("b", { top_links: [{ player_id: "c", weight: 6 }] }),
        profile("c"),
      ],
      G,
      "in_possession",
    );
    const { kept, cut } = splitEdges(net, "a");
    expect(kept).toEqual([{ a: "b", b: "c", weight: 6 }]);
    expect(cut.map((e) => e.weight)).toEqual([3, 10]);
  });

  it("en çok süre alan N oyuncuyu tutar; seçili oyuncu her zaman dahil", () => {
    const squad = [
      profile("a", { minutes: 3000, top_links: [{ player_id: "c", weight: 5 }] }),
      profile("b", { minutes: 2000 }),
      profile("c", { minutes: 100 }),
    ];
    expect(buildNetwork(squad, G, "in_possession", { limit: 2 }).nodes.map((n) => n.id)).toEqual(["a", "b"]);
    const withC = buildNetwork(squad, G, "in_possession", { limit: 2, include: "c" });
    expect(withC.nodes.map((n) => n.id)).toEqual(["a", "b", "c"]);
    expect(withC.edges).toEqual([{ a: "a", b: "c", weight: 5 }]);
    expect(withC.total).toBe(3);
  });
});

describe("metrikler", () => {
  const team = [
    profile("a", { xt_per90: 0.3 }),
    profile("b", { xt_per90: 0.1 }),
    profile("c", { xt_per90: 0.2 }),
    profile("d", { xt_per90: 0.9, phase_group: "set_piece" }),
  ];

  it("takım içi sıra aynı faz grubunda, büyükten küçüğe", () => {
    expect(teamRank(team, "c", "in_possession", "xt_per90")).toEqual({
      rank: 2,
      of: 3,
      values: [0.3, 0.1, 0.2],
    });
  });

  it("faz grubuna göre metrik sırası değişir; savunmada pres önde", () => {
    expect(metricsFor("in_possession")[0]?.key).toBe("pagerank");
    expect(metricsFor("out_of_possession")[0]?.key).toBe("press_out_per90");
  });
});

describe("senaryo etkisi", () => {
  function impact(over: Partial<TeamImpactOut> = {}): TeamImpactOut {
    const player = (id: string, ge: number, observed: PlayerImpactOut["observed"] = null): PlayerImpactOut => ({
      player_id: id,
      player_name: id.toUpperCase(),
      player_short_name: null,
      simulated: { pass_volume: 0.1, global_efficiency: ge, clustering: 0, algebraic_connectivity: 0 },
      observed,
    });
    return {
      team_id: "t",
      phase_group: "in_possession",
      network: "pass_network",
      metrics: ["pass_volume", "global_efficiency", "clustering", "algebraic_connectivity"],
      baseline: { pass_volume: 500, global_efficiency: 0.5, clustering: 0.4, algebraic_connectivity: 2 },
      players: [
        player("b", 0.02),
        player("a", 0.08, { n_absent: 5, n_present: 30, effect: { global_efficiency: 0.03 } }),
        player("c", 0.02),
      ],
      data_version: "d",
      algorithm_version: "1.0.0",
      ...over,
    };
  }

  it("seçili metriğe göre büyükten küçüğe sıralar (eşitlikte ad)", () => {
    const ranked = rankImpacts(impact(), "global_efficiency");
    expect(ranked.map((r) => [r.rank, r.player.player_id])).toEqual([
      [1, "a"],
      [2, "b"],
      [2, "c"],
    ]);
  });

  it("metrik tanımları motorun sırasıyla; varsayılan ağ verimliliği", () => {
    expect(impactMetrics(impact()).map((m) => m.key)).toEqual([
      "pass_volume",
      "global_efficiency",
      "clustering",
      "algebraic_connectivity",
    ]);
    expect(DEFAULT_IMPACT_METRIC).toBe("global_efficiency");
    expect(isImpactMetric("pagerank")).toBe(false);
  });

  it("çubuk ölçeği sıfırı içerir, uç değerde ±%25'te kırpılır", () => {
    expect(changeDomain([0.16, 0.09, -0.03, -0.55])).toEqual({ lo: -0.25, hi: 0.16 });
    expect(changeDomain([0.1, 0.02])).toEqual({ lo: 0, hi: 0.1 });
    expect(changeDomain([])).toEqual({ lo: 0, hi: 0 });
    const up = barGeometry(0.16, { lo: -0.25, hi: 0.16 });
    expect(up.zero).toBeCloseTo(0.25 / 0.41);
    expect([up.start, up.end, up.clipped]).toEqual([up.zero, 1, false]);
    expect(barGeometry(-0.55, { lo: -0.25, hi: 0.16 })).toMatchObject({ start: 0, clipped: true });
    const half = barGeometry(0.05, { lo: 0, hi: 0.1 });
    expect([half.zero, half.start, half.clipped]).toEqual([0, 0, false]);
    expect(half.end).toBeCloseTo(0.5);
  });

  it("savunma görünümü: pres zinciri etiketi, tek metrik ve kendi varsayılanı", () => {
    const defence = impact({ phase_group: "out_of_possession", network: "defensive_chain", metrics: ["pass_volume"] });
    const [def] = impactMetrics(defence);
    expect(def?.key).toBe("pass_volume");
    expect(def?.label).toBe("Pres zinciri");
    expect(impactMetric("pass_volume").label).toBe("Pas hacmi");
    expect(impactMetric("pass_volume", "defensive_chain").label).toBe("Pres zinciri");
    expect(defaultImpactMetric("defensive_chain")).toBe("pass_volume");
    expect(defaultImpactMetric("pass_network")).toBe(DEFAULT_IMPACT_METRIC);
  });

  it("görünüm URL parametresi ve faz grubu", () => {
    expect(parseImpactView("savunma")).toBe("defence");
    expect(parseImpactView(null)).toBe("attack");
    expect(parseImpactView("x")).toBe("attack");
    expect(impactViewParam("defence")).toBe("savunma");
    expect(impactViewParam("attack")).toBeNull();
    expect(impactViewPhase("defence")).toBe("out_of_possession");
    expect(impactViewPhase("attack")).toBe("in_possession");
  });

  it("düşüşü işaretli yüzde olarak yazar", () => {
    expect(formatChange(0.123)).toBe("−%12");
    expect(formatChange(-0.03)).toBe("+%3");
    expect(formatChange(0.001)).toBe("%0");
  });

  it("gözlenen etkiyi maç sayısıyla okunur kılar", () => {
    const a = impact().players[1]!;
    expect(observedSummary(a.observed, "global_efficiency")).toEqual({
      available: true,
      change: "−%3",
      basis: "5 maç yokken, 30 maç varken",
    });
    expect(observedSummary(null, "global_efficiency")).toEqual({
      available: false,
      change: null,
      basis: "Yeterli yokluk maçı yok (en az 3 yokken ve 3 varken)",
    });
  });
});

describe("biçimlendirme", () => {
  it("Türkçe sayı ve etiketler", () => {
    expect(formatNumber(0.1234, 2)).toBe("0,12");
    expect(formatMinutes(2345)).toBe("2.345 dk");
    expect(positionLabel("MD")).toBe("Orta saha");
    expect(positionLabel(null)).toBe("—");
    expect(phaseLabel("out_of_possession")).toBe("Savunma");
    expect(shortName("Mohamed Salah")).toBe("Salah");
    expect(shortName("Fernandinho")).toBe("Fernandinho");
    expect(labelName({ player_name: "Mohamed  Salah Ghaly", player_short_name: "M. Salah" })).toBe("M. Salah");
    expect(labelName({ player_name: "Roberto Firmino", player_short_name: null })).toBe("Firmino");
  });
});

describe("arama", () => {
  it("I/ı/İ ve aksan farkını yok sayar", async () => {
    const { matchesQuery } = await import("../src");
    expect(matchesQuery("Manchester City", "city")).toBe(true);
    expect(matchesQuery("Manchester City", "CITY")).toBe(true);
    expect(matchesQuery("İstanbul Başakşehir", "istanbul basak")).toBe(true);
    expect(matchesQuery("Arsenal", "city")).toBe(false);
  });
});
