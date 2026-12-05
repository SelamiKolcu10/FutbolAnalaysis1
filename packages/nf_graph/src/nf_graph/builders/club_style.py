"""ClubStyleNetwork: kulüpler arası oyun stili benzerliği (iki katmanlı kulüp ağının stil katmanı).

Stil vektörü = [hücum aksiyonlarının bölge dağılımı | savunma aksiyonlarının bölge dağılımı];
her yarı kendi içinde toplam 1'e normalize edilir. Kanonik yön (soldan sağa hücum) sayesinde
farklı liglerdeki takımlar karşılaştırılabilir. Kenar: her kulüp ile en benzer `k` kulübü
(kosinüs, yönsüz).
"""

from collections.abc import Iterable, Sequence

import numpy as np

from nf_core import DEFAULT_GRID, Capability, MatchData, Phase, PitchGrid
from nf_graph.builders.common import DEFENSIVE_TYPES, builders, in_phases, make_card
from nf_graph.graph import Edge, Graph, Node

VERSION = "1.0.0"


def style_vectors(
    matches: Sequence[MatchData],
    *,
    attack_phases: Iterable[Phase] = (),
    defence_phases: Iterable[Phase] = (),
    grid: PitchGrid = DEFAULT_GRID,
) -> dict[str, list[float]]:
    attack_set, defence_set = frozenset(attack_phases), frozenset(defence_phases)
    zones = {z: i for i, z in enumerate(grid.zones())}
    n = len(zones)
    counts: dict[str, np.ndarray] = {}  # type: ignore[type-arg]
    for md in matches:
        for team in (md.match.home_team_id, md.match.away_team_id):
            counts.setdefault(team, np.zeros(2 * n))
        for a in md.actions:
            col = zones[grid.zone_of(a.start_x, a.start_y)]
            vec = counts[a.team_id]
            if a.action_type in DEFENSIVE_TYPES:
                if in_phases(a, defence_set):
                    vec[n + col] += 1.0
            elif in_phases(a, attack_set):
                vec[col] += 1.0
    result = {}
    for team, vec in sorted(counts.items()):
        out = vec.copy()
        for half in (slice(0, n), slice(n, 2 * n)):
            total = out[half].sum()
            if total > 0:
                out[half] /= total
        result[team] = [float(v) for v in out]
    return result


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    x, y = np.asarray(a), np.asarray(b)
    norm = float(np.linalg.norm(x) * np.linalg.norm(y))
    return float(x @ y / norm) if norm else 0.0


@builders.register("club_style", requires={Capability.EVENTS}, version=VERSION)
def build_club_style(
    matches: Sequence[MatchData],
    *,
    attack_phases: Iterable[Phase] = (),
    defence_phases: Iterable[Phase] = (),
    grid: PitchGrid = DEFAULT_GRID,
    k: int = 5,
) -> Graph:
    attack, defence = tuple(attack_phases), tuple(defence_phases)
    vectors = style_vectors(matches, attack_phases=attack, defence_phases=defence, grid=grid)
    teams = sorted(vectors)
    weights: dict[tuple[str, str], float] = {}
    for t in teams:
        scored = sorted(
            ((cosine(vectors[t], vectors[u]), u) for u in teams if u != t), reverse=True
        )
        for sim, u in scored[:k]:
            weights[(min(t, u), max(t, u))] = sim
    return Graph(
        card=make_card(
            "club_style",
            VERSION,
            matches,
            None,
            (),
            weight="cosine",
            params={
                "k": k,
                "attack_phases": [p.value for p in sorted(attack)],
                "defence_phases": [p.value for p in sorted(defence)],
            },
        ),
        nodes=tuple(Node(node_id=t, kind="team", attrs={"style": list(vectors[t])}) for t in teams),
        edges=tuple(Edge(source=s, target=t, weight=w) for (s, t), w in sorted(weights.items())),
        directed=False,
    )
