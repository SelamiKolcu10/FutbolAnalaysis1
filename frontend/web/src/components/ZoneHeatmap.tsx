import type { RoleProfileOut } from "@nf/api-client";
import { formatPercent, playerPoint, zoneName, zones, type PitchGeometry } from "@nf/domain";
import { useState } from "react";
import { Pitch, type Orientation } from "./Pitch";

interface Props {
  profile: RoleProfileOut;
  g: PitchGeometry;
  orientation: Orientation;
  label: string;
}

const STEPS = 12; // sıralı ramp: --seq-0 … --seq-12
const LABEL_FROM = 8; // bu adımdan itibaren hücre üstüne yüzde yazılır (kontrast testli)

/** Düşük paylar yüzeye çekilir (koyu temada ramp'in düşük ucu tek başına yeterince geri çekilmez). */
const fade = (t: number) => Math.min(1, 0.2 + 1.6 * t);

/** Oyuncunun aksiyonlarının bölgelere dağılımı (tek ton sıralı ramp) ve ortalama temas konumu. */
export function ZoneHeatmap({ profile, g, orientation, label }: Props) {
  const [hover, setHover] = useState<number | null>(null);
  const zs = zones(g);
  const max = Math.max(0, ...profile.zone_share);
  const step = (s: number) => (max > 0 ? Math.round((STEPS * s) / max) : 0);
  const c = playerPoint(profile, g);

  return (
    <>
      <Pitch
        g={g}
        orientation={orientation}
        label={label}
        linesOnTop
        overlay={(p) => {
          if (hover === null) return null;
          const z = zs[hover]!;
          const [x, y] = p.point(z.cx, z.cy);
          return (
            <div className="tooltip" style={{ left: x, top: y }} role="status">
              <div className="tooltip__title">{formatPercent(profile.zone_share[hover] ?? 0)} aksiyon</div>
              <div className="meta">{zoneName(z, g)}</div>
            </div>
          );
        }}
      >
        {(p) => (
          <>
            {zs.map((z, i) => {
              const share = profile.zone_share[i] ?? 0;
              const k = step(share);
              const [ax, ay] = p.point(z.x0, z.y0);
              const [bx, by] = p.point(z.x1, z.y1);
              const x = Math.min(ax, bx) + 1;
              const y = Math.min(ay, by) + 1;
              const w = Math.abs(bx - ax) - 2;
              const h = Math.abs(by - ay) - 2;
              return (
                <g key={z.id} onPointerEnter={() => setHover(i)} onPointerLeave={() => setHover(null)}>
                  <rect
                    className="zone-cell"
                    x={x}
                    y={y}
                    width={w}
                    height={h}
                    rx={2}
                    style={{
                      fill: share > 0 ? `var(--seq-${k})` : "transparent",
                      opacity: fade(max > 0 ? share / max : 0) * (hover !== null && hover !== i ? 0.7 : 1),
                    }}
                  />
                  {k >= LABEL_FROM && (
                    <text
                      className="zone-label"
                      x={x + w / 2}
                      y={y + h / 2 + 4}
                      textAnchor="middle"
                      style={{ fill: "var(--color-on-seq-strong)" }}
                    >
                      {formatPercent(share)}
                    </text>
                  )}
                </g>
              );
            })}
            {c &&
              (() => {
                const [cx, cy] = p.point(c.x, c.y);
                return (
                  <g aria-hidden="true">
                    <circle cx={cx} cy={cy} r={7} style={{ fill: "var(--color-highlight)", stroke: "var(--color-surface)", strokeWidth: 2 }} />
                  </g>
                );
              })()}
          </>
        )}
      </Pitch>
      <div className="legend">
        <span className="legend__item">
          <svg className="legend__swatch" width="96" height="10" aria-hidden="true">
            <defs>
              <linearGradient id="seq-legend">
                {[0, 3, 6, 9, 12].map((k) => (
                  <stop key={k} offset={`${(k / 12) * 100}%`} style={{ stopColor: `var(--seq-${k})` }} />
                ))}
              </linearGradient>
            </defs>
            <rect width="96" height="10" rx="2" fill="url(#seq-legend)" />
          </svg>
          Aksiyon payı: %0 → {formatPercent(max)}
        </span>
        <span className="legend__item">
          <svg className="legend__swatch" width="14" height="14" aria-hidden="true">
            <circle cx="7" cy="7" r="5" style={{ fill: "var(--color-highlight)" }} />
          </svg>
          {c?.estimated ? "Bölge ağırlık merkezi" : "Ortalama temas konumu"}
        </span>
      </div>
      <table className="visually-hidden">
        <caption>Bölgelere göre aksiyon payı</caption>
        <tbody>
          {zs.map((z, i) => (
            <tr key={z.id}>
              <th scope="row">{zoneName(z, g)}</th>
              <td>{formatPercent(profile.zone_share[i] ?? 0)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
