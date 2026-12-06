import { describe, expect, it } from "vitest";
import {
  flowRows,
  formatIndicator,
  formatZ,
  indicatorLabel,
  isNotable,
  matchOutcome,
  resultLabel,
  windowLabel,
} from "../src";

describe("maç sonrası raporu", () => {
  it("gösterge etiketleri ve biçimleri", () => {
    expect(indicatorLabel("passes")).toBe("Başarılı pas");
    expect(formatIndicator("action_share", 0.674)).toBe("%67");
    expect(formatIndicator("xt", 3.312)).toBe("3,31");
    expect(formatIndicator("passes", null)).toBe("—");
  });

  it("z ve dikkat çeken eşiği", () => {
    expect(formatZ(2.14)).toBe("+2,1");
    expect(formatZ(-0.44)).toBe("−0,4");
    expect(formatZ(null)).toBe("—");
    expect(isNotable({ z: -1.6 })).toBe(true);
    expect(isNotable({ z: 1.4 })).toBe(false);
    expect(isNotable({ z: null })).toBe(false);
  });

  it("sonuç etiketi takımın bakışından", () => {
    expect(resultLabel({ goals_for: 4, goals_against: 0 })).toBe("4–0 G");
    expect(resultLabel({ goals_for: 1, goals_against: 1 })).toBe("1–1 B");
    expect(resultLabel({ goals_for: 0, goals_against: 2 })).toBe("0–2 M");
  });

  it("maç içi akış: dönem etiketleri ve baskın taraf", () => {
    expect(windowLabel({ start: 0, end: 15 })).toBe("0–15");
    expect(windowLabel({ start: 90, end: null })).toBe("90+");
    const rows = flowRows(
      [
        { start: 0, end: 15, xt: 0.4, passes: 60 },
        { start: 15, end: 30, xt: 0.1, passes: 50 },
      ],
      [
        { start: 0, end: 15, xt: 0.1, passes: 30 },
        { start: 15, end: 30, xt: 0.1, passes: 40 },
      ],
    );
    expect(rows.map((r) => [r.label, r.leader])).toEqual([
      ["0–15", "home"],
      ["15–30", null],
    ]);
  });
});

describe("matchOutcome", () => {
  it("takımın bakışından sonuç", () => {
    expect(matchOutcome({ goals_for: 2, goals_against: 1 })).toBe("G");
    expect(matchOutcome({ goals_for: 1, goals_against: 1 })).toBe("B");
    expect(matchOutcome({ goals_for: 0, goals_against: 3 })).toBe("M");
    expect(matchOutcome({ goals_for: null, goals_against: 1 })).toBeNull();
  });
});
