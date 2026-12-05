import { describe, expect, it } from "vitest";
import { makeProjection } from "../src/components/Pitch";

const G = { length: 105, width: 68, columns: 6, rows: 4 };

describe("saha projeksiyonu (kanonik SPADL: y = 0 hücum edenin sağ taç çizgisi)", () => {
  it("yatay: hücum sağa, sağ kanat altta", () => {
    const p = makeProjection(G, "horizontal", 109); // 1 px / m (PAD 2)
    const [ownGoalX] = p.point(0, 34);
    const [oppGoalX] = p.point(105, 34);
    expect(oppGoalX).toBeGreaterThan(ownGoalX);
    const [, rightY] = p.point(50, 0);
    const [, leftY] = p.point(50, 68);
    expect(rightY).toBeGreaterThan(leftY); // SVG'de y aşağı artar → sağ kanat altta
    expect(p.height).toBeCloseTo(72);
  });

  it("dikey: hücum yukarı, sağ kanat sağda", () => {
    const p = makeProjection(G, "vertical", 72);
    const [, ownGoalY] = p.point(0, 34);
    const [, oppGoalY] = p.point(105, 34);
    expect(oppGoalY).toBeLessThan(ownGoalY);
    const [rightX] = p.point(50, 0);
    const [leftX] = p.point(50, 68);
    expect(rightX).toBeGreaterThan(leftX);
  });
});
