import { describe, expect, it } from "vitest";
import type { SimilarOut, TeamOut } from "@nf/api-client";
import { SIMILARITY_CHECK, similarView } from "../src";

const ranking = (ids: string[]) =>
  ids.map((id, i) => ({
    rank: i + 1,
    player_id: id,
    team_id: id === "p3" ? "t9" : "t2",
    player_name: `Oyuncu ${id}`,
    player_short_name: id === "p2" ? "O. İki" : null,
    score: 0.99 - i / 100,
  }));

const similar: SimilarOut[] = [
  { player_id: "p1", competition_id: "c1", phase_group: "in_possession", method: "simrank", ranking: ranking(["p2", "p3", "p4"]),
    data_version: "d", algorithm_version: "1.0.0+1.1.0", provenance_key: "k" },
  { player_id: "p1", competition_id: "c1", phase_group: "out_of_possession", method: "simrank", ranking: ranking(["p5"]),
    data_version: "d", algorithm_version: "1.0.0+1.1.0", provenance_key: "k" },
];
const teams = [{ team_id: "t2", name: "Bayern München" }] as TeamOut[];

describe("benzer roller", () => {
  it("seçili fazın sıralamasını takım adıyla verir, sınırı uygular; skor gösterilmez", () => {
    const view = similarView(similar, "in_possession", teams, 2)!;
    expect(view.items).toEqual([
      { rank: 1, playerId: "p2", teamId: "t2", name: "Oyuncu p2", label: "O. İki", teamName: "Bayern München" },
      // takım listede yoksa kimlik görünür
      { rank: 2, playerId: "p3", teamId: "t9", name: "Oyuncu p3", label: "p3", teamName: "t9" },
    ]);
    expect(view.more).toBe(1);
  });

  it("faza göre güven düzeyi doğrulamadan gelir; savunma zayıf", () => {
    expect(similarView(similar, "in_possession", teams)!.level).toBe("iyi");
    expect(similarView(similar, "out_of_possession", teams)!.level).toBe("zayıf");
    expect(similarView(similar, "in_possession", teams)!.hit10).toBe(SIMILARITY_CHECK.hit10.in_possession);
  });

  it("lig değiştiren oyuncu: seçili takımın ligindeki sıralama gelir", () => {
    const both: SimilarOut[] = [
      ...similar,
      { ...similar[0]!, competition_id: "c2", ranking: ranking(["p7"]) },
    ];
    expect(similarView(both, "in_possession", teams, 5, "c2")!.items.map((i) => i.playerId)).toEqual(["p7"]);
    expect(similarView(both, "in_possession", teams, 5, "c1")!.items[0]!.playerId).toBe("p2");
    // lig bilinmiyorsa ilk satır
    expect(similarView(both, "in_possession", teams)!.items[0]!.playerId).toBe("p2");
  });

  it("faz için sonuç yoksa (uygun değil) null", () => {
    expect(similarView(similar, "set_piece", teams)).toBeNull();
    expect(similarView(undefined, "in_possession", teams)).toBeNull();
  });
});
