"""PassNetwork: oyuncular arası başarılı pas ağı."""

from collections.abc import Iterable, Sequence

from nf_core import Capability, MatchData, Phase
from nf_graph.builders.common import (
    PASS_TYPES,
    builders,
    in_phases,
    make_card,
    sorted_actions,
    successful_passes,
)
from nf_graph.graph import Edge, Graph, Node

VERSION = "1.0.0"


@builders.register("pass_network", requires={Capability.EVENTS}, version=VERSION)
def build_pass_network(
    matches: Sequence[MatchData],
    *,
    team_id: str,
    phases: Iterable[Phase] = (),
    weight: str = "count",
) -> Graph:
    """Düğüm = oyuncu (ort. konum, aksiyon ve pas sayısı); kenar passer → alıcı.

    weight="count": başarılı pas sayısı; weight="xt": pasların ürettiği pozitif xT toplamı
    (aksiyonlarda `xt` alanı dolu olmalı, bkz. nf_enrich.xt).
    """
    if weight not in ("count", "xt"):
        raise ValueError(f"bilinmeyen ağırlık: {weight!r} (count | xt)")
    phase_set = frozenset(phases)
    weights: dict[tuple[str, str], float] = {}
    positions: dict[str, list[tuple[float, float]]] = {}
    passes: dict[str, int] = {}

    for md in matches:
        for a in sorted_actions(md):
            if a.team_id != team_id or a.player_id is None or not in_phases(a, phase_set):
                continue
            positions.setdefault(a.player_id, []).append((a.start_x, a.start_y))
            if a.action_type in PASS_TYPES:
                passes[a.player_id] = passes.get(a.player_id, 0) + 1
        for p, receiver in successful_passes(md):
            if p.team_id == team_id and in_phases(p, phase_set):
                key = (str(p.player_id), str(receiver.player_id))
                if weight == "xt":
                    if p.xt is None:
                        raise ValueError("aksiyonlarda xT yok; önce nf_enrich.xt uygulanmalı")
                    value = max(p.xt, 0.0)
                else:
                    value = 1.0
                weights[key] = weights.get(key, 0.0) + value

    players = sorted(set(passes) | {r for _, r in weights})
    nodes = []
    for pid in players:
        pts = positions.get(pid, [])
        x = sum(p[0] for p in pts) / len(pts) if pts else None
        y = sum(p[1] for p in pts) / len(pts) if pts else None
        nodes.append(
            Node(
                node_id=pid,
                kind="player",
                attrs={
                    "x": round(x, 2) if x is not None else None,
                    "y": round(y, 2) if y is not None else None,
                    "actions": len(pts),
                    "passes": passes.get(pid, 0),
                },
            )
        )
    return Graph(
        card=make_card("pass_network", VERSION, matches, team_id, phase_set, weight=weight),
        nodes=tuple(nodes),
        edges=tuple(Edge(source=s, target=t, weight=w) for (s, t), w in sorted(weights.items())),
    )
