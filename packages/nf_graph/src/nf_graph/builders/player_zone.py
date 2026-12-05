"""PlayerZoneGraph: oyuncu ↔ saha bölgesi iki parçalı ağı (sistemin omurgası).

Bölgeler her takımda ortak olduğu için farklı takımlardaki oyuncular aynı grafta
karşılaştırılabilir (benzerlik motorunun girdisi).
"""

from collections.abc import Iterable, Sequence

from pydantic import JsonValue

from nf_core import DEFAULT_GRID, Capability, MatchData, Phase, PitchGrid
from nf_graph.builders.common import (
    DEFENSIVE_TYPES,
    PASS_TYPES,
    builders,
    in_phases,
    make_card,
    sorted_actions,
    successful_passes,
)
from nf_graph.graph import Edge, Graph, Node

VERSION = "1.1.0"
RELATIONS = ("pass_origin", "reception", "defensive")


@builders.register("player_zone", requires={Capability.EVENTS}, version=VERSION)
def build_player_zone(
    matches: Sequence[MatchData],
    *,
    team_id: str | None,
    phases: Iterable[Phase] = (),
    relations: Iterable[str] = RELATIONS,
    grid: PitchGrid = DEFAULT_GRID,
) -> Graph:
    """Kenar oyuncu–bölge; ağırlık = seçilen ilişkilerin toplamı.

    - pass_origin: oyuncu bu bölgeden pas denedi
    - reception: oyuncu bu bölgede başarılı pas aldı
    - defensive: oyuncu bu bölgede savunma aksiyonu yaptı
    Oyuncu düğümünde `x`, `y` = seçili ilişkilerdeki temasların ortalama konumu, `touches` = sayısı.
    `team_id=None` → maçlardaki tüm oyuncular (lig çapında karşılaştırma için).
    """
    selected = tuple(relations)
    unknown = set(selected) - set(RELATIONS)
    if unknown:
        raise ValueError(f"bilinmeyen ilişki(ler): {sorted(unknown)}")
    phase_set = frozenset(phases)
    counts: dict[tuple[str, str], dict[str, int]] = {}
    location: dict[str, list[float]] = {}  # oyuncu → [x toplamı, y toplamı, temas]

    def add(player: str | None, x: float, y: float, relation: str) -> None:
        if player is None:
            return
        counts.setdefault((player, grid.zone_of(x, y)), dict.fromkeys(RELATIONS, 0))[relation] += 1
        if relation in selected:
            acc = location.setdefault(player, [0.0, 0.0, 0.0])
            acc[0] += x
            acc[1] += y
            acc[2] += 1

    def wanted(team: str) -> bool:
        return team_id is None or team == team_id

    for md in matches:
        for a in sorted_actions(md):
            if not wanted(a.team_id) or not in_phases(a, phase_set):
                continue
            if a.action_type in PASS_TYPES:
                add(a.player_id, a.start_x, a.start_y, "pass_origin")
            elif a.action_type in DEFENSIVE_TYPES:
                add(a.player_id, a.start_x, a.start_y, "defensive")
        for p, receiver in successful_passes(md):
            if wanted(p.team_id) and in_phases(p, phase_set):
                add(receiver.player_id, p.end_x, p.end_y, "reception")

    edges = []
    for (player, zone), rel in sorted(counts.items()):
        weight = float(sum(rel[r] for r in selected))
        if weight > 0:
            edges.append(Edge(source=player, target=zone, weight=weight, attrs=dict(rel)))
    players = sorted({e.source for e in edges})
    zones = sorted({e.target for e in edges})
    nodes = [
        Node(
            node_id=p,
            kind="player",
            attrs={
                "x": location[p][0] / location[p][2],
                "y": location[p][1] / location[p][2],
                "touches": int(location[p][2]),
            },
        )
        for p in players
    ]
    nodes += [
        Node(node_id=z, kind="zone", attrs={"x": grid.center(z)[0], "y": grid.center(z)[1]})
        for z in zones
    ]
    params: dict[str, JsonValue] = {
        "relations": list(selected),
        "grid": [grid.columns, grid.rows],
    }
    return Graph(
        card=make_card("player_zone", VERSION, matches, team_id, phase_set, params=params),
        nodes=tuple(nodes),
        edges=tuple(edges),
        directed=False,
    )
