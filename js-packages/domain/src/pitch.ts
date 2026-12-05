import type { MetaOut } from "@nf/api-client";

/** Saha koordinatları kanoniktir: x boyuna (0 = kendi kalesi, takım soldan sağa hücum eder), y enine. */
export interface PitchGeometry {
  length: number;
  width: number;
  columns: number;
  rows: number;
}

export interface Zone {
  id: string;
  col: number;
  row: number;
  x0: number;
  y0: number;
  x1: number;
  y1: number;
  cx: number;
  cy: number;
}

export interface Point {
  x: number;
  y: number;
}

export function geometry(meta: MetaOut): PitchGeometry {
  return { length: meta.pitch.length, width: meta.pitch.width, columns: meta.grid.columns, rows: meta.grid.rows };
}

/** API'deki `zone_share` sırasıyla: sütun dış döngü, satır iç döngü (`z{sütun}_{satır}`). */
export function zones(g: PitchGeometry): Zone[] {
  const w = g.length / g.columns;
  const h = g.width / g.rows;
  const out: Zone[] = [];
  for (let col = 0; col < g.columns; col++) {
    for (let row = 0; row < g.rows; row++) {
      const x0 = col * w;
      const y0 = row * h;
      out.push({ id: `z${col}_${row}`, col, row, x0, y0, x1: x0 + w, y1: y0 + h, cx: x0 + w / 2, cy: y0 + h / 2 });
    }
  }
  return out;
}

/** Bölge paylarının ağırlık merkezi (gerçek ortalama konumun yaklaşığı); payı yoksa `null`. */
export function centroid(zoneShare: readonly number[], g: PitchGeometry): Point | null {
  const zs = zones(g);
  let total = 0;
  let x = 0;
  let y = 0;
  zoneShare.forEach((s, i) => {
    const z = zs[i];
    if (!z || s <= 0) return;
    total += s;
    x += s * z.cx;
    y += s * z.cy;
  });
  return total > 0 ? { x: x / total, y: y / total } : null;
}
