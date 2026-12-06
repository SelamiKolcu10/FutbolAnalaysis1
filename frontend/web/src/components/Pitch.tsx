import type { PitchGeometry } from "@nf/domain";
import type { ReactNode } from "react";
import { useElementWidth } from "../platform/hooks";

/**
 * Yatay: hücum sağa, hücum edenin sağ kanadı altta. Dikey (telefon): hücum yukarı, sağ kanat sağda.
 * Kanonik y = 0 sağ taç çizgisi olduğundan (SPADL) iki yönde de y ters çevrilir.
 */
export type Orientation = "horizontal" | "vertical";

const PAD = 2; // saha çevresindeki boşluk (m)

export interface Projection {
  point: (x: number, y: number) => [number, number];
  scale: number; // px / m
  width: number;
  height: number;
}

export function makeProjection(g: PitchGeometry, o: Orientation, width: number): Projection {
  const horizontal = o === "horizontal";
  const viewW = (horizontal ? g.length : g.width) + 2 * PAD;
  const viewH = (horizontal ? g.width : g.length) + 2 * PAD;
  const s = width / viewW;
  const point = horizontal
    ? (x: number, y: number): [number, number] => [(x + PAD) * s, (g.width - y + PAD) * s]
    : (x: number, y: number): [number, number] => [(g.width - y + PAD) * s, (g.length - x + PAD) * s];
  return { point, scale: s, width, height: viewH * s };
}

function aspect(g: PitchGeometry, o: Orientation) {
  const long = g.length + 2 * PAD;
  const short = g.width + 2 * PAD;
  return o === "horizontal" ? `${long} / ${short}` : `${short} / ${long}`;
}

/** Saha işaretleri (FIFA ölçüleri, metre) — her yönde aynı kodla çizilir. */
function PitchLines({ g, p }: { g: PitchGeometry; p: Projection }) {
  const { length: L, width: W } = g;
  const cy = W / 2;
  const fmt = ([x, y]: [number, number]) => `${x.toFixed(1)},${y.toFixed(1)}`;
  const rect = (x0: number, y0: number, x1: number, y1: number) =>
    `M${fmt(p.point(x0, y0))}L${fmt(p.point(x1, y0))}L${fmt(p.point(x1, y1))}L${fmt(p.point(x0, y1))}Z`;
  const arc = (spotX: number, dir: 1 | -1) => {
    const r = 9.15;
    const t = Math.acos(5.5 / r); // ceza sahası çizgisinin dışında kalan yay
    const pts = Array.from({ length: 13 }, (_, i) => {
      const a = -t + (2 * t * i) / 12;
      return fmt(p.point(spotX + dir * r * Math.cos(a), cy + r * Math.sin(a)));
    });
    return `M${pts.join("L")}`;
  };
  const d = [
    rect(0, 0, L, W),
    `M${fmt(p.point(L / 2, 0))}L${fmt(p.point(L / 2, W))}`,
    rect(0, cy - 20.16, 16.5, cy + 20.16),
    rect(L - 16.5, cy - 20.16, L, cy + 20.16),
    rect(0, cy - 9.16, 5.5, cy + 9.16),
    rect(L - 5.5, cy - 9.16, L, cy + 9.16),
    rect(-1.2, cy - 3.66, 0, cy + 3.66),
    rect(L, cy - 3.66, L + 1.2, cy + 3.66),
    arc(11, 1),
    arc(L - 11, -1),
  ].join("");
  const [ccx, ccy] = p.point(L / 2, cy);
  const spots = [p.point(11, cy), p.point(L - 11, cy), [ccx, ccy] as [number, number]];
  return (
    <g aria-hidden="true">
      <path className="pitch-line" d={d} />
      <circle className="pitch-line" cx={ccx} cy={ccy} r={9.15 * p.scale} />
      {spots.map(([x, y], i) => (
        <circle key={i} cx={x} cy={y} r={1.5} style={{ fill: "var(--color-pitch-line)" }} />
      ))}
    </g>
  );
}

/** Saha zemini: her zaman en altta (ısı haritası hücreleri ve işaretler üstte kalır). */
function PitchTurf({ g, p }: { g: PitchGeometry; p: Projection }) {
  const corners = [p.point(0, 0), p.point(g.length, 0), p.point(g.length, g.width), p.point(0, g.width)];
  return <path className="pitch-turf" aria-hidden="true" d={`M${corners.map(([x, y]) => `${x},${y}`).join("L")}Z`} />;
}

interface PitchProps {
  g: PitchGeometry;
  orientation: Orientation;
  label: string;
  /** Etkileşimli içerik varsa `group` (çocuklar erişilebilir kalır), yoksa `img`. */
  interactive?: boolean;
  /** Isı haritası gibi opak katmanlarda işaretler üstte çizilir. */
  linesOnTop?: boolean;
  children?: (p: Projection) => ReactNode;
  overlay?: (p: Projection) => ReactNode;
}

export function Pitch({ g, orientation, label, interactive, linesOnTop, children, overlay }: PitchProps) {
  const [ref, width] = useElementWidth<HTMLDivElement>();
  const p = width > 0 ? makeProjection(g, orientation, width) : null;
  return (
    <div ref={ref} className={`pitch pitch--${orientation}`} style={{ aspectRatio: aspect(g, orientation) }}>
      {p && (
        <svg width={p.width} height={p.height} role={interactive ? "group" : "img"} aria-label={label}>
          <PitchTurf g={g} p={p} />
          {!linesOnTop && <PitchLines g={g} p={p} />}
          {children?.(p)}
          {linesOnTop && <PitchLines g={g} p={p} />}
        </svg>
      )}
      {p && overlay?.(p)}
    </div>
  );
}
