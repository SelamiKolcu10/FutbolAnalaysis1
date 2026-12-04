"""Saha üzerinde ağ çizimi (PNG). Tek takım = tek seri: lejant yok, başlık ağı adlandırır;
ağırlık kenar kalınlığı + saydamlıkla, oyuncu hacmi düğüm boyutuyla kodlanır."""

from collections.abc import Mapping
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # ekransız çizim

import matplotlib.pyplot as plt  # noqa: E402
from mplsoccer import Pitch  # noqa: E402

from nf_graph.graph import Graph  # noqa: E402

# Varsayılan dataviz paleti (açık mod): yüzey, metin, kategorik 1. yuva
SURFACE = "#fcfcfb"
TEXT_PRIMARY = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
SERIES = "#2a78d6"


def draw_network(
    graph: Graph,
    positions: Mapping[str, tuple[float, float]],
    node_sizes: Mapping[str, float],
    labels: Mapping[str, str],
    title: str,
    subtitle: str,
    path: Path,
    *,
    max_nodes: int = 14,
    min_edge_share: float = 0.15,
) -> Path:
    """Yönlü kenarlar iki yön toplanarak çizilir. En hacimli `max_nodes` oyuncu ve en güçlü
    kenarın `min_edge_share` katından ağır kenarlar gösterilir (okunabilirlik)."""
    nodes = sorted(
        (n for n in node_sizes if n in positions), key=lambda n: node_sizes[n], reverse=True
    )[:max_nodes]
    keep = set(nodes)
    undirected = graph.undirected()
    edges = [e for e in undirected.edges if e.source in keep and e.target in keep]
    max_w = max((e.weight for e in edges), default=0.0)
    edges = [e for e in edges if max_w and e.weight >= min_edge_share * max_w]

    pitch = Pitch(
        pitch_type="custom",
        pitch_length=105,
        pitch_width=68,
        pitch_color=SURFACE,
        line_color="#c9c8c3",
        linewidth=1,
    )
    fig, ax = pitch.draw(figsize=(10, 7))
    fig.set_facecolor(SURFACE)

    for e in sorted(edges, key=lambda e: e.weight):
        share = e.weight / max_w
        (x1, y1), (x2, y2) = positions[e.source], positions[e.target]
        pitch.lines(
            x1,
            y1,
            x2,
            y2,
            lw=1 + 9 * share,
            color=SERIES,
            alpha=0.15 + 0.6 * share,
            ax=ax,
            zorder=1,
        )

    max_size = max((node_sizes[n] for n in nodes), default=1.0) or 1.0
    for n in nodes:
        x, y = positions[n]
        pitch.scatter(
            x,
            y,
            s=150 + 900 * node_sizes[n] / max_size,
            color=SERIES,
            edgecolors=SURFACE,
            linewidth=2,  # örtüşen işaretlerde yüzey halkası
            ax=ax,
            zorder=2,
        )
        pitch.annotate(
            labels.get(n, n),
            xy=(x, y - 3.2),
            ax=ax,
            ha="center",
            va="center",
            fontsize=8,
            color=TEXT_PRIMARY,
            zorder=3,
        )

    ax.set_title(title, fontsize=14, color=TEXT_PRIMARY, loc="left", pad=22)
    ax.text(
        0.0, 1.01, subtitle, transform=ax.transAxes, fontsize=9, color=TEXT_SECONDARY, va="bottom"
    )
    ax.annotate(
        "hücum yönü →",
        xy=(0.5, -0.02),
        xycoords="axes fraction",
        ha="center",
        va="top",
        fontsize=8,
        color=TEXT_SECONDARY,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120, facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)
    return path
