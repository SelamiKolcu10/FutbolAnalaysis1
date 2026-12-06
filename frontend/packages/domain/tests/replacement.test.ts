import { describe, expect, it } from "vitest";
import type { PlayerImpactOut, ReplacementOut } from "@nf/api-client";
import { replacementView } from "../src";

const candidate = (id: string, name: string, position: string, minutes: number) => ({
  player_id: id,
  player_name: name,
  player_short_name: null,
  position,
  minutes,
});

function player(replacement: ReplacementOut | null): PlayerImpactOut {
  return {
    player_id: "h",
    player_name: "Hub Oyuncu",
    player_short_name: null,
    simulated: {},
    observed: null,
    replacement,
  };
}

describe("yerine kim oynar", () => {
  it("olası yedekleri sırayla, mevki ve dakikayla, gerçekte oynadığı maçla verir", () => {
    const view = replacementView(
      player({
        likely: [candidate("e", "Eli Ek", "MD", 1234.4), candidate("f", "Fa Fo", "FW", 900)],
        observed: [{ player_id: "e", player_name: "Eli Ek", player_short_name: "E. Ek", matches: 3 }],
        ambiguous: 1,
      }),
      "MD",
    );
    expect(view).not.toBeNull();
    expect(view!.likely.map((c) => [c.rank, c.label, c.detail, c.samePosition, c.observedMatches])).toEqual([
      [1, "Ek", "Orta saha · 1.234 dk", true, 3],
      [2, "Fo", "Forvet · 900 dk", false, 0],
    ]);
    expect(view!.observed).toEqual([{ playerId: "e", name: "Eli Ek", label: "E. Ek", matches: 3 }]);
    expect(view!.absences).toBe(4);
    expect(view!.observedNote).toBe("4 yokluk maçı; 3 maçta yerine geçen belli");
  });

  it("hiç maç kaçırmayan ve yedeği belirlenemeyen oyuncu için nedeni yazar", () => {
    const never = replacementView(player({ likely: [], observed: [], ambiguous: 0 }), "DF");
    expect(never!.absences).toBe(0);
    expect(never!.observedNote).toBe("Sezon boyunca hiç maç kaçırmadı; gerçek yedek gözlenemedi");
    const unclear = replacementView(player({ likely: [], observed: [], ambiguous: 2 }), "DF");
    expect(unclear!.observedNote).toBe(
      "2 yokluk maçı; ilk 11'de birden çok değişiklik olduğu için yerine geçen belirlenemedi",
    );
  });

  it("yedek sonucu yoksa null", () => {
    expect(replacementView(player(null), "MD")).toBeNull();
    expect(replacementView({ ...player(null), replacement: undefined }, "MD")).toBeNull();
  });
});
