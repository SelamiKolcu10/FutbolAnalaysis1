"""DefensiveChainNetwork: pres zinciri. Takım arkadaşı B'nin topu kazanmasından önceki kısa
pencerede A savunma aksiyonu yaptı → A → B.

A'nın aksiyonu başarısız müdahale/faul olabileceği gibi, A'nın kısa süreli top kazanıp topu
yeniden kaybetmesi (ikinci top) de olabilir. Wyscout SPADL'de ikili mücadelelerin çoğu
`tackle` olarak gelmediği için rakip possession'ı içinde kalma şartı aranmaz (v1.0.0).
"""

from collections.abc import Iterable, Sequence

from nf_core import Action, Capability, MatchData, Phase
from nf_graph.builders.common import (
    DEFENSIVE_TYPES,
    RESTART_TYPES,
    builders,
    in_phases,
    make_card,
    possession_owners,
    sorted_actions,
)
from nf_graph.graph import Edge, Graph, Node

VERSION = "1.0.0"


def _regains(actions: list[Action], owners: dict[int, str], team_id: str) -> list[int]:
    """Takımın açık oyunda topu kazandığı aksiyonların indeksleri: rakip possession'ından
    sonra takımın yeni possession'ını başlatan ilk aksiyon (duran top hariç)."""
    result = []
    for i in range(1, len(actions)):
        a, prev = actions[i], actions[i - 1]
        if (
            a.possession_id != prev.possession_id
            and a.team_id == team_id
            and owners[a.possession_id] == team_id  # type: ignore[index]
            and owners[prev.possession_id] != team_id  # type: ignore[index]
            and a.period_id == prev.period_id
            and a.action_type not in RESTART_TYPES
            and a.player_id is not None
        ):
            result.append(i)
    return result


@builders.register("defensive_chain", requires={Capability.EVENTS}, version=VERSION)
def build_defensive_chain(
    matches: Sequence[MatchData],
    *,
    team_id: str,
    phases: Iterable[Phase] = (),
    window_seconds: float = 5.0,
) -> Graph:
    """Kenar A → B, ağırlık = A'nın baskısından sonra B'nin topu kazandığı durum sayısı.

    `phases` pres aksiyonunun fazına uygulanır (ör. yalnız karşı-pres).
    """
    phase_set = frozenset(phases)
    weights: dict[tuple[str, str], float] = {}
    for md in matches:
        actions = sorted_actions(md)
        owners = possession_owners(md)
        for r in _regains(actions, owners, team_id):
            winner = actions[r]
            pressers: set[str] = set()
            for p in reversed(actions[:r]):
                if p.period_id != winner.period_id:
                    break
                if winner.time_seconds - p.time_seconds > window_seconds:
                    break
                if (
                    p.team_id == team_id
                    and p.action_type in DEFENSIVE_TYPES
                    and p.player_id is not None
                    and p.player_id != winner.player_id
                    and in_phases(p, phase_set)
                ):
                    pressers.add(p.player_id)
            for presser in pressers:
                key = (presser, str(winner.player_id))
                weights[key] = weights.get(key, 0.0) + 1.0

    players = sorted({p for pair in weights for p in pair})
    return Graph(
        card=make_card(
            "defensive_chain",
            VERSION,
            matches,
            team_id,
            phase_set,
            params={"window_seconds": window_seconds},
        ),
        nodes=tuple(Node(node_id=p, kind="player") for p in players),
        edges=tuple(Edge(source=s, target=t, weight=w) for (s, t), w in sorted(weights.items())),
    )
