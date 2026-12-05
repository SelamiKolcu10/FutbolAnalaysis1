"""ClubTransferNetwork: kulüpler arası oyuncu transferleri (iki katmanlı kulüp ağının transfer
katmanı). Kenar kaynak → hedef kulüp, ağırlık = transfer sayısı. `before` verilirse yalnızca o
tarihten önceki transferler (backtest kesmesi). Kaynağı bilinmeyen transfer kenar üretmez."""

from collections.abc import Sequence
from datetime import date

from nf_core import MatchData, Transfer
from nf_graph.builders.common import builders, make_card
from nf_graph.graph import Edge, Graph, Node

VERSION = "1.0.0"


@builders.register("club_transfer", version=VERSION)
def build_club_transfer(
    matches: Sequence[MatchData],
    *,
    transfers: Sequence[Transfer],
    before: date | None = None,
) -> Graph:
    weights: dict[tuple[str, str], float] = {}
    clubs: set[str] = set()
    for t in transfers:
        if before is not None and t.date >= before:
            continue
        clubs.add(t.to_team_id)
        if t.from_team_id is None:
            continue
        clubs.add(t.from_team_id)
        key = (t.from_team_id, t.to_team_id)
        weights[key] = weights.get(key, 0.0) + 1.0
    return Graph(
        card=make_card(
            "club_transfer",
            VERSION,
            matches,
            None,
            (),
            params={"before": before.isoformat() if before else None},
        ),
        nodes=tuple(Node(node_id=c, kind="team") for c in sorted(clubs)),
        edges=tuple(Edge(source=s, target=t, weight=w) for (s, t), w in sorted(weights.items())),
    )
