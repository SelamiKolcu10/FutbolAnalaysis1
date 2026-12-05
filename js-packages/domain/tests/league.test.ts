import { describe, expect, it } from "vitest";
import type { TeamOut } from "@nf/api-client";
import { countryLabel, findLeague, leaguesOf } from "../src";

function team(id: string, name: string, competition: string, country: string | null): TeamOut {
  return {
    team_id: id,
    name,
    competition_id: competition,
    competition_name: `${country ?? "Bilinmeyen"} first division`,
    country,
    season: "2017/2018",
    players: 20,
  };
}

describe("ligler", () => {
  const teams = [
    team("t1", "Arsenal", "wyscout:364", "England"),
    team("t2", "Bayern", "wyscout:426", "Germany"),
    team("t3", "Chelsea", "wyscout:364", "England"),
    team("t4", "Eibar", "wyscout:795", "Spain"),
  ];

  it("takımları lige göre gruplar; ligler Türkçe ülke adına göre, takımlar geldiği sırada", () => {
    const leagues = leaguesOf(teams);
    expect(leagues.map((l) => [l.competition_id, l.label])).toEqual([
      ["wyscout:426", "Almanya"],
      ["wyscout:364", "İngiltere"],
      ["wyscout:795", "İspanya"],
    ]);
    expect(leagues[1]!.teams.map((t) => t.name)).toEqual(["Arsenal", "Chelsea"]);
    expect(leagues[1]).toMatchObject({ name: "England first division", season: "2017/2018" });
  });

  it("ülke yoksa lig adı etiket olur (Faz 5g öncesi yayın)", () => {
    const [league] = leaguesOf([team("t9", "X", "c", null)]);
    expect(league!.label).toBe("Bilinmeyen first division");
  });

  it("ülke adını çevirir, bilinmeyeni olduğu gibi bırakır", () => {
    expect(countryLabel("Germany")).toBe("Almanya");
    expect(countryLabel("Narnia")).toBe("Narnia");
  });

  it("lig seçimi: bilinmeyen veya boş kimlik tüm ligler demektir", () => {
    const leagues = leaguesOf(teams);
    expect(findLeague(leagues, "wyscout:795")?.label).toBe("İspanya");
    expect(findLeague(leagues, "yok")).toBeNull();
    expect(findLeague(leagues, null)).toBeNull();
  });
});
