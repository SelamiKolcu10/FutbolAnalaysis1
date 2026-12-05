import type { MetaOut } from "@nf/api-client";

/**
 * Saha koordinatları kanoniktir (SPADL): x boyuna (0 = kendi kalesi, takım soldan sağa hücum eder),
 * y enine ve yukarı artar; y = 0 hücum eden takımın SAĞ taç çizgisidir.
 */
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

const THIRDS = ["Savunma üçte biri", "Orta üçte bir", "Hücum üçte biri"];
const LANES_4 = ["sağ kanat", "sağ iç koridor", "sol iç koridor", "sol kanat"]; // satır 0 = y 0

/** Okunur bölge adı (satır 0 hücum edenin sağ kanadı). */
export function zoneName(zone: Zone, g: PitchGeometry): string {
  const third = THIRDS[Math.min(2, Math.floor((zone.col * 3) / g.columns))];
  const lane = g.rows === 4 ? LANES_4[zone.row] : `şerit ${zone.row + 1}`;
  return `${third} · ${lane}`;
}

/**
 * Oyuncunun sahadaki noktası: rol motorunun ortalama temas konumu (`avg_x`, `avg_y`; bölge
 * paylarıyla aynı temaslar). Eski sonuçlarda yoksa bölge ağırlık merkezine düşer (`estimated`).
 */
export function playerPoint(
  p: { avg_x?: number | null; avg_y?: number | null; zone_share: readonly number[] },
  g: PitchGeometry,
): (Point & { estimated: boolean }) | null {
  if (p.avg_x != null && p.avg_y != null) return { x: p.avg_x, y: p.avg_y, estimated: false };
  const c = centroid(p.zone_share, g);
  return c ? { ...c, estimated: true } : null;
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
