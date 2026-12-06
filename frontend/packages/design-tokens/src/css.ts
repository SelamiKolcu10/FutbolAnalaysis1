import type { Palette } from "./tokens";
import { font, motion, radius, sequentialRamp, shadow, space, text } from "./tokens";

const kebab = (s: string) => s.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`);

/** Web için CSS özel özellikleri: renkler temaya göre, ölçüler temadan bağımsız. */
export function toCssVariables(
  palette: Palette,
  { withScales = true, ramp = sequentialRamp.light as readonly string[] } = {},
): string {
  const lines = Object.entries(palette).map(([k, v]) => `--color-${kebab(k)}: ${v};`);
  ramp.forEach((v, i) => lines.push(`--seq-${i}: ${v};`));
  if (withScales) {
    Object.entries(space).forEach(([k, v]) => lines.push(`--space-${k}: ${v}px;`));
    Object.entries(radius).forEach(([k, v]) => lines.push(`--radius-${k}: ${v}px;`));
    Object.entries(shadow).forEach(([k, v]) => lines.push(`--shadow-${k}: ${v};`));
    Object.entries(text).forEach(([k, v]) => {
      lines.push(`--text-${k}: ${v.size}px;`, `--leading-${k}: ${v.line}px;`);
    });
    lines.push(
      `--font-display: ${font.display};`,
      `--font-body: ${font.body};`,
      `--motion-fast: ${motion.fast}ms;`,
      `--motion-base: ${motion.base}ms;`,
      `--ease-out: ${motion.easeOut};`,
    );
  }
  return lines.join("\n");
}
