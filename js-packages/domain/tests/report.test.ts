import { describe, expect, it } from "vitest";
import type { ReportPlayer } from "@nf/api-client";
import { dependencyNote, reportSection } from "../src";

const player = (over: Partial<ReportPlayer> = {}): ReportPlayer => ({
  player_id: "p",
  player_name: "P",
  value: 0.12,
  ...over,
});

describe("rakip raporu", () => {
  it("bölüm biçimleri", () => {
    expect(reportSection({ key: "build_up" })?.format(0.123)).toBe("%12");
    expect(reportSection({ key: "threat" })?.format(0.4)).toBe("0,40");
    expect(reportSection({ key: "press" })?.format(2.46)).toBe("2,5");
    expect(reportSection({ key: "dependency_attack" })?.format(0.12)).toBe("−%12");
    expect(reportSection({ key: "nope" })).toBeNull();
  });

  it("bağımlılık notu gözlenen etki ve yedekle", () => {
    expect(dependencyNote(player({ observed: 0.05, observed_absent: 4, replacement_name: "E. Ek" }))).toBe(
      "Gerçekte −%5 (4 maç yokken) · Olası yedek: E. Ek",
    );
    expect(dependencyNote(player())).toBeNull();
  });
});
