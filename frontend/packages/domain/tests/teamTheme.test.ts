import { describe, expect, it } from "vitest";
import { contrastRatio, ensureContrast, mix, teamCode, teamTheme } from "../src";

const DARK = { ground: "#0f1526", ink: "#eef1f8" };
const LIGHT = { ground: "#ffffff", ink: "#0b1020" };

const team = (name: string, primary: string | null, secondary: string | null = "#ffffff", code: string | null = null) => ({
  name,
  code,
  primary_color: primary,
  secondary_color: secondary,
});

// Zor örnekler: lacivert (TOT), açık mavi (MCI), sarı (BVB), siyah (NEW), beyaz (SWA).
const HARD = [
  team("Tottenham Hotspur", "#132257"),
  team("Manchester City", "#6cabdd", "#1c2c5b"),
  team("Borussia Dortmund", "#fde100", "#000000"),
  team("Newcastle United", "#241f20"),
  team("Swansea City", "#ffffff", "#121212"),
  team("Liverpool", "#c8102e"),
];

describe.each([
  ["koyu", DARK],
  ["açık", LIGHT],
])("%s zemin", (_, { ground, ink }) => {
  it.each(HARD.map((t) => [t.name, t]))("%s: eşikler sağlanır", (_n, t) => {
    const th = teamTheme(t, ground, ink);
    expect(contrastRatio(th.accent, ground)).toBeGreaterThanOrEqual(3);
    expect(contrastRatio(th.accentText, ground)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(th.crestFg, th.primary)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(th.crestEdge, ground)).toBeGreaterThanOrEqual(1.5);
    expect(contrastRatio(ink, th.heroFrom)).toBeGreaterThanOrEqual(4.5);
    expect(contrastRatio(ink, th.heroTo)).toBeGreaterThanOrEqual(4.5);
  });
});

describe("teamTheme", () => {
  it("yeterli kontrastlı rengi değiştirmez", () => {
    expect(teamTheme(team("Liverpool", "#c8102e"), LIGHT.ground, LIGHT.ink).accent).toBe("#c8102e");
  });

  it("koyu zeminde lacivert açılır, tonu korunur (mavi kalır)", () => {
    const a = teamTheme(team("Tottenham Hotspur", "#132257"), DARK.ground, DARK.ink).accent;
    expect(a).not.toBe("#132257");
    const [r, , b] = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16));
    expect(b!).toBeGreaterThan(r!);
  });

  it("kimliği olmayan takım addan deterministik renk ve kod alır", () => {
    const a = teamTheme(team("Köln", null, null), DARK.ground, DARK.ink);
    const b = teamTheme(team("Köln", null, null), DARK.ground, DARK.ink);
    expect(a).toEqual(b);
    expect(a.code).toBe("KOL");
    expect(a.primary).toMatch(/^#[0-9a-f]{6}$/);
  });

  it("sunucu kodunu kullanır", () => {
    expect(teamCode({ name: "Liverpool", code: "LIV" })).toBe("LIV");
  });
});

describe("renk yardımcıları", () => {
  it("mix uçları", () => {
    expect(mix("#000000", "#ffffff", 0)).toBe("#000000");
    expect(mix("#000000", "#ffffff", 1)).toBe("#ffffff");
  });

  it("ensureContrast rastgele renklerde eşiği sağlar", () => {
    for (let i = 0; i < 200; i++) {
      const c = `#${((i * 2654435761) >>> 8).toString(16).padStart(6, "0").slice(0, 6)}`;
      for (const g of [DARK.ground, LIGHT.ground]) {
        expect(contrastRatio(ensureContrast(c, g, 4.5), g)).toBeGreaterThanOrEqual(4.5);
      }
    }
  });
});
