"""ZoneFlowNetwork: topun bölgeden bölgeye taşınması (başarılı pas ve top sürme)."""

from collections.abc import Iterable, Sequence

from nf_core import DEFAULT_GRID, ActionResult, ActionType, Capability, MatchData, Phase, PitchGrid
from nf_graph.builders.common import PASS_TYPES, builders, in_phases, make_card, sorted_actions
from nf_graph.graph import Edge, Graph, Node

VERSION = "1.0.0"
_MOVE_TYPES = PASS_TYPES | {ActionType.DRIBBLE}


@builders.register("zone_flow", requires={Capability.EVENTS}, version=VERSION)
def build_zone_flow(
    matches: Sequence[MatchData],
    *,
    team_id: str,
    phases: Iterable[Phase] = (),
    grid: PitchGrid = DEFAULT_GRID,
) -> Graph:
    """Kenar başlangıç bölgesi → bitiş bölgesi; aynı bölgede kalan top öz-döngüdür."""
    phase_set = frozenset(phases)
    weights: dict[tuple[str, str], float] = {}
    for md in matches:
        for a in sorted_actions(md):
            if (
                a.team_id == team_id
                and a.action_type in _MOVE_TYPES
                and a.result is ActionResult.SUCCESS
                and in_phases(a, phase_set)
            ):
                key = (grid.zone_of(a.start_x, a.start_y), grid.zone_of(a.end_x, a.end_y))
                weights[key] = weights.get(key, 0.0) + 1.0
    zones = sorted({z for pair in weights for z in pair})
    return Graph(
        card=make_card(
            "zone_flow",
            VERSION,
            matches,
            team_id,
            phase_set,
            params={"grid": [grid.columns, grid.rows]},
        ),
        nodes=tuple(
            Node(node_id=z, kind="zone", attrs={"x": grid.center(z)[0], "y": grid.center(z)[1]})
            for z in zones
        ),
        edges=tuple(Edge(source=s, target=t, weight=w) for (s, t), w in sorted(weights.items())),
    )
