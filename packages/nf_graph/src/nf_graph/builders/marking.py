"""MarkingBipartite (Faz 6j): rakip topa sahipken kim kimi tutuyor, el değiştirme nerede.

Takip verisi gerekir. Her örnek karede savunan takımın alan oyuncuları ↔ rakibin alan oyuncuları
(kaleciler hariç) Macar algoritmasıyla eşlenir (maliyet = uzaklık); `radius_m` içindeki çiftler
"tutma" sayılır. Kenar savunan → hücumcu, ağırlık = kare sayısı (1 fps'te saniye). El değiştirme:
ardışık iki örnek karede bir hücumcuyu tutan savunan değişirse eski savunan el vermiştir.
docs/plans/2026-12-06-faz6j-marking-bipartite.md
"""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

import numpy as np
from scipy.optimize import linear_sum_assignment

from nf_core import Capability, MatchData, Phase, TrackingPoint
from nf_graph.builders.common import builders, make_card
from nf_graph.graph import Edge, Graph, Node

VERSION = "1.0.0"
RADIUS_M = 10.0
_GOALKEEPER = "GK"


@dataclass(frozen=True)
class Mark:
    match_id: str
    period_id: int
    frame: int
    defender: str
    attacker: str
    distance: float


def marking_assignments(
    md: MatchData,
    team_id: str,
    *,
    radius_m: float = RADIUS_M,
    detected_only: bool = False,
) -> list[Mark]:
    """`team_id` savunurken (rakip topa sahip) karelerdeki tutma çiftleri, kare sırasıyla."""
    keepers = {p.player_id for p in md.appearances if p.position == _GOALKEEPER}
    opponent = md.match.away_team_id if team_id == md.match.home_team_id else md.match.home_team_id
    frames: dict[tuple[int, int], list[TrackingPoint]] = defaultdict(list)
    for t in md.tracking:
        if (
            t.player_id is not None
            and t.possession_team_id == opponent
            and t.player_id not in keepers
            and (t.detected or not detected_only)
        ):
            frames[(t.period_id, t.frame)].append(t)
    marks: list[Mark] = []
    for (period, frame), points in sorted(frames.items()):
        defenders = [t for t in points if t.team_id == team_id]
        attackers = [t for t in points if t.team_id == opponent]
        if not defenders or not attackers:
            continue
        d_xy = np.array([[t.x, t.y] for t in defenders])
        a_xy = np.array([[t.x, t.y] for t in attackers])
        cost = np.linalg.norm(d_xy[:, None, :] - a_xy[None, :, :], axis=2)
        for r, c in zip(*linear_sum_assignment(cost), strict=True):
            distance = float(cost[r, c])
            if distance <= radius_m:
                marks.append(
                    Mark(
                        md.match.match_id,
                        period,
                        frame,
                        str(defenders[r].player_id),
                        str(attackers[c].player_id),
                        distance,
                    )
                )
    return marks


def _sample_step(marks: Sequence[Mark]) -> int | None:
    """Örnek kareler arası en küçük aralık (aynı dönem)."""
    frames = sorted({(m.period_id, m.frame) for m in marks})
    gaps = [b[1] - a[1] for a, b in zip(frames, frames[1:], strict=False) if a[0] == b[0]]
    positive = [g for g in gaps if g > 0]
    return min(positive) if positive else None


def handovers(marks: Sequence[Mark]) -> list[tuple[str, str, str]]:
    """(el veren, el alan, hücumcu): ardışık örnek karelerde hücumcunun savunanı değişti."""
    step = _sample_step(marks)
    if step is None:
        return []
    by_attacker: dict[tuple[str, str], list[Mark]] = defaultdict(list)
    for m in marks:
        by_attacker[(m.match_id, m.attacker)].append(m)
    result = []
    for (_, attacker), ms in by_attacker.items():
        ms.sort(key=lambda m: (m.period_id, m.frame))
        for a, b in zip(ms, ms[1:], strict=False):
            if (
                a.period_id == b.period_id
                and b.frame - a.frame == step
                and a.defender != b.defender
            ):
                result.append((a.defender, b.defender, attacker))
    return result


@builders.register("marking", requires={Capability.LINEUPS, Capability.TRACKING}, version=VERSION)
def build_marking(
    matches: Sequence[MatchData],
    *,
    team_id: str,
    phases: Iterable[Phase] = (),
    radius_m: float = RADIUS_M,
    detected_only: bool = False,
) -> Graph:
    """İki parçalı: savunan → hücumcu, ağırlık = tutma kare sayısı. `phases` kullanılmaz (takip
    karelerinde faz etiketi yok; savunma = rakibin topa sahip olduğu kareler)."""
    weights: dict[tuple[str, str], float] = defaultdict(float)
    frames: dict[str, int] = defaultdict(int)
    marked: dict[str, set[str]] = defaultdict(set)
    given: dict[str, int] = defaultdict(int)
    for md in matches:
        marks = marking_assignments(md, team_id, radius_m=radius_m, detected_only=detected_only)
        for m in marks:
            weights[(m.defender, m.attacker)] += 1.0
            frames[m.defender] += 1
            marked[m.defender].add(m.attacker)
        for giver, _, _ in handovers(marks):
            given[giver] += 1
    defenders = sorted(frames)
    attackers = sorted({a for _, a in weights} - set(defenders))
    nodes = [
        Node(
            node_id=d,
            kind="player",
            attrs={
                "side": "defender",
                "marking_frames": frames[d],
                "marked_players": len(marked[d]),
                "handovers_out": given[d],
            },
        )
        for d in defenders
    ] + [Node(node_id=a, kind="player", attrs={"side": "attacker"}) for a in attackers]
    return Graph(
        card=make_card(
            "marking",
            VERSION,
            matches,
            team_id,
            phases,
            weight="frames",
            params={"radius_m": radius_m, "detected_only": detected_only},
        ),
        nodes=tuple(nodes),
        edges=tuple(Edge(source=s, target=t, weight=w) for (s, t), w in sorted(weights.items())),
    )
