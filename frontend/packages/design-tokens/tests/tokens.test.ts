import { describe, expect, it } from "vitest";
import { dark, light, sequential, sequentialRamp, toCssVariables } from "../src";

/** WCAG göreli parlaklık ve kontrast oranı. */
function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  }) as [number, number, number];
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
const contrast = (a: string, b: string) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x) as [number, number];
  return (hi + 0.05) / (lo + 0.05);
};

describe.each([
  ["açık", light],
  ["koyu", dark],
])("%s tema", (_, p) => {
  it("metin rolleri yüzey ve sayfa üzerinde AA (4.5:1) sağlar", () => {
    for (const role of ["ink", "inkSecondary", "inkMuted", "accentText", "highlightText", "danger"] as const) {
      for (const bg of [p.page, p.surface, p.sunken, p.raised]) {
        expect(contrast(p[role], bg), `${role} / ${bg}`).toBeGreaterThanOrEqual(4.5);
      }
    }
  });

  it("veri işaretleri yüzeyde en az 3:1", () => {
    expect(contrast(p.accent, p.surface)).toBeGreaterThanOrEqual(3);
    expect(contrast(p.highlight, p.surface)).toBeGreaterThanOrEqual(3);
  });

  it("saha çizgisi saha zemininde seçilir, saha zemini sayfadan ayrışır", () => {
    expect(contrast(p.pitchLine, p.pitch)).toBeGreaterThanOrEqual(1.6);
    expect(contrast(p.ink, p.pitch)).toBeGreaterThanOrEqual(4.5);
  });

  it("vurgu dolgusu üzerindeki metin okunur", () => {
    expect(contrast(p.onAccent, p.accent)).toBeGreaterThanOrEqual(3);
  });
});

describe("sıralı ramp", () => {
  it("açıktan koyuya tekdüze", () => {
    const l = sequential.map(luminance);
    l.slice(1).forEach((v, i) => expect(v).toBeLessThan(l[i]!));
  });
});

describe("toCssVariables", () => {
  it("renkleri kebab-case değişken olarak üretir", () => {
    const css = toCssVariables(light);
    expect(css).toContain("--color-ink-secondary: #3d4560;");
    expect(css).toContain("--shadow-md: ");
    expect(css).toContain("--radius-lg: 12px;");
    expect(css).toContain("--space-4: 16px;");
    expect(css).toContain("--seq-0: #cde2fb;");
  });

  it("yalnızca renk isteğinde ölçek üretmez; koyu ramp ters", () => {
    const css = toCssVariables(dark, { withScales: false, ramp: sequentialRamp.dark });
    expect(css).not.toContain("--space");
    expect(css).toContain("--seq-0: #0d366b;");
  });

  it("güçlü ramp uçlarındaki etiket okunur (≥4.5:1)", () => {
    for (const i of [8, 12]) {
      expect(contrast(light.onSeqStrong, sequentialRamp.light[i]!)).toBeGreaterThanOrEqual(4.5);
      expect(contrast(dark.onSeqStrong, sequentialRamp.dark[i]!)).toBeGreaterThanOrEqual(4.5);
    }
  });
});
