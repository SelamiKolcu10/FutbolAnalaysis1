import {
  formatNumber,
  positionLabel,
  type NetworkNode,
  type PassNetwork,
  type PitchGeometry,
} from "@nf/domain";
import { useMemo, useState, type KeyboardEvent } from "react";
import { Pitch, type Orientation } from "./Pitch";

interface Props {
  network: PassNetwork;
  g: PitchGeometry;
  orientation: Orientation;
  label: string;
  selectedId?: string | undefined;
  /** Senaryo: ağdan çıkarılan oyuncu (soluk, bağlantıları kesik çizgi). */
  removedId?: string | undefined;
  onSelect: (playerId: string) => void;
}

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));

const LABEL_H = 15;
const CHAR_W = 6.6; // 12px IBM Plex Sans ortalama karakter genişliği (yaklaşık)

/**
 * Açgözlü etiket yerleşimi: önce odaktaki oyuncu, sonra komşuları, sonra PageRank sırası.
 * Önceki bir etiketle çakışan etiket çizilmez (ad ipucunda ve listede durur).
 */
function placeLabels(
  nodes: NetworkNode[],
  activeId: string | null,
  neighbours: Set<string>,
  anchor: (n: NetworkNode) => { cx: number; cy: number; r: number },
  priorityId?: string,
): Set<string> {
  const rank = (n: NetworkNode) => (n.id === activeId || n.id === priorityId ? 0 : neighbours.has(n.id) ? 1 : 2);
  const candidates = nodes
    .filter((n) => activeId === null || rank(n) < 2)
    .sort((a, b) => rank(a) - rank(b) || b.pagerank - a.pagerank);
  type Box = { x0: number; x1: number; y0: number; y1: number };
  const hit = (a: Box, b: Box) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
  // Düğüm daireleri de engeldir: etiket başka bir oyuncunun noktasını örtmesin.
  const discs = nodes.map((n) => {
    const { cx, cy, r } = anchor(n);
    return { id: n.id, box: { x0: cx - r, x1: cx + r, y0: cy - r, y1: cy + r } };
  });
  const boxes: Box[] = [];
  const shown = new Set<string>();
  for (const n of candidates) {
    const { cx, cy, r } = anchor(n);
    const half = (n.label.length * CHAR_W) / 2 + 3;
    const top = cy + r + 3;
    const box = { x0: cx - half, x1: cx + half, y0: top, y1: top + LABEL_H };
    if (boxes.some((b) => hit(b, box))) continue;
    // Öncelikli düğümün (senaryoda çıkarılan oyuncu) etiketi bir noktayı örtse de çizilir.
    if (n.id !== priorityId && discs.some((d) => d.id !== n.id && hit(d.box, box))) continue;
    boxes.push(box);
    shown.add(n.id);
  }
  return shown;
}

/**
 * Pas ağı. Düğüm boyutu = PageRank, çizgi kalınlığı ve tonu = pas sayısı (tek ton sıralı ramp).
 * Üzerine gelinen ya da seçilen oyuncunun bağlantıları turuncu vurgulanır, gerisi geri çekilir.
 */
export function PassNetworkChart({ network, g, orientation, label, selectedId, removedId, onSelect }: Props) {
  const [hoverId, setHoverId] = useState<string | null>(null);
  const activeId = hoverId ?? selectedId ?? null;
  const byId = useMemo(() => new Map(network.nodes.map((n) => [n.id, n])), [network]);
  const neighbours = useMemo(() => {
    const s = new Set<string>();
    if (!activeId) return s;
    for (const e of network.edges) {
      if (e.a === activeId) s.add(e.b);
      if (e.b === activeId) s.add(e.a);
    }
    return s;
  }, [network, activeId]);

  const onKey = (id: string) => (ev: KeyboardEvent) => {
    if (ev.key === "Enter" || ev.key === " ") {
      ev.preventDefault();
      onSelect(id);
    }
  };

  const hovered = hoverId ? byId.get(hoverId) : undefined;

  return (
    <Pitch
      g={g}
      orientation={orientation}
      label={label}
      interactive
      overlay={(p) => {
        if (!hovered) return null;
        const [x, y] = p.point(hovered.x, hovered.y);
        const best = hovered.profile.top_links[0];
        const bestName = best ? byId.get(best.player_id)?.label ?? null : null;
        return (
          <div className="tooltip" style={{ left: x, top: y }} role="status">
            <div className="tooltip__title">{hovered.name}</div>
            <div className="meta">{positionLabel(hovered.position)}</div>
            <dl>
              <dt>PageRank</dt>
              <dd>{formatNumber(hovered.pagerank, 3)}</dd>
              <dt>xT / 90</dt>
              <dd>{formatNumber(hovered.profile.xt_per90, 3)}</dd>
              {best && bestName && (
                <>
                  <dt>En güçlü bağ</dt>
                  <dd>
                    {bestName} · {Math.round(best.weight)} pas
                  </dd>
                </>
              )}
            </dl>
          </div>
        );
      }}
    >
      {(p) => {
        const radius = (pr: number) =>
          clamp((0.9 + 1.5 * Math.sqrt(pr / (network.maxPagerank || 1))) * p.scale, 5, 15);
        const labelled = placeLabels(
          network.nodes,
          activeId,
          neighbours,
          (n) => {
            const [cx, cy] = p.point(n.x, n.y);
            return { cx, cy, r: radius(n.pagerank) };
          },
          removedId,
        );
        return (
          <>
            <g>
              {network.edges.map((e) => {
                const a = byId.get(e.a)!;
                const b = byId.get(e.b)!;
                const t = e.weight / (network.maxWeight || 1);
                const [x1, y1] = p.point(a.x, a.y);
                const [x2, y2] = p.point(b.x, b.y);
                const incident = activeId !== null && (e.a === activeId || e.b === activeId);
                const cut = removedId !== undefined && (e.a === removedId || e.b === removedId);
                const dim = activeId !== null && !incident;
                return (
                  <line
                    key={`${e.a}|${e.b}`}
                    className="net-edge"
                    x1={x1}
                    y1={y1}
                    x2={x2}
                    y2={y2}
                    strokeLinecap="round"
                    strokeDasharray={cut ? "2 6" : undefined}
                    style={{
                      stroke: incident || cut ? "var(--color-highlight)" : `var(--seq-${Math.round(3 + 9 * t)})`,
                      strokeWidth: 1 + 5 * t,
                      opacity: dim ? 0.12 : cut ? 0.75 : 0.9,
                    }}
                  />
                );
              })}
            </g>
            <g>
              {network.nodes.map((n) => {
                const [cx, cy] = p.point(n.x, n.y);
                const r = radius(n.pagerank);
                const isActive = n.id === activeId;
                const isSelected = n.id === selectedId;
                const isRemoved = n.id === removedId;
                const dim = activeId !== null && !isActive && !neighbours.has(n.id);
                return (
                  <g
                    key={n.id}
                    className="net-node"
                    role="button"
                    tabIndex={0}
                    aria-pressed={isSelected}
                    aria-label={`${n.name}, ${positionLabel(n.position)}, PageRank ${formatNumber(n.pagerank, 3)}${isRemoved ? ", senaryoda çıkarıldı" : ""}`}
                    onClick={() => onSelect(n.id)}
                    onKeyDown={onKey(n.id)}
                    onPointerEnter={() => setHoverId(n.id)}
                    onPointerLeave={() => setHoverId(null)}
                    onFocus={() => setHoverId(n.id)}
                    onBlur={() => setHoverId(null)}
                  >
                    <circle cx={cx} cy={cy} r={Math.max(r, 22)} fill="transparent" />
                    <circle className="net-node__focus" cx={cx} cy={cy} r={r + 4} />
                    {isRemoved ? (
                      <circle
                        className="net-node__dot net-node__dot--removed"
                        cx={cx}
                        cy={cy}
                        r={r}
                        strokeDasharray="3 3"
                        style={{ opacity: dim ? 0.3 : 1 }}
                      />
                    ) : (
                      <circle
                        className={isActive || isSelected ? "net-node__dot net-node__dot--hot" : "net-node__dot"}
                        cx={cx}
                        cy={cy}
                        r={r}
                        style={{
                          fill: isActive || isSelected ? "var(--color-highlight)" : "var(--team-accent, var(--color-accent))",
                          opacity: dim ? 0.3 : 1,
                        }}
                      />
                    )}
                  </g>
                );
              })}
            </g>
            {/* Etiketler tüm düğümlerin üstünde ayrı katmanda (hale ile okunur kalır). */}
            <g aria-hidden="true">
              {network.nodes
                .filter((n) => labelled.has(n.id))
                .map((n) => {
                  const [cx, cy] = p.point(n.x, n.y);
                  return (
                    <text key={n.id} className="net-node__label" x={cx} y={cy + radius(n.pagerank) + 14} textAnchor="middle">
                      {n.label}
                    </text>
                  );
                })}
            </g>
          </>
        );
      }}
    </Pitch>
  );
}
