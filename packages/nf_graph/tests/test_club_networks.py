"""İki katmanlı kulüp ağı: stil (kosinüs kNN) ve transfer katmanları."""

from datetime import date
from typing import Any

import pytest

from nf_core import Transfer
from nf_graph.builders import build
from nf_graph.builders.club_style import cosine, style_vectors


def _match(make: Any, mid: str, day: int, home: str, away: str, spots: dict[str, Any]) -> Any:
    lineups = {home: [(f"{home}1", 0, 90, "MD"), (f"{home}2", 0, 90, "MD")],
               away: [(f"{away}1", 0, 90, "MD"), (f"{away}2", 0, 90, "MD")]}  # fmt: skip
    chains = {home: [[f"{home}1", f"{home}2"]] * 3, away: [[f"{away}1", f"{away}2"]] * 3}
    return make(mid, day, home, away, lineups, chains, spots=spots)


def test_style_vectors_and_knn_edges(lineup_match: Any) -> None:
    # x ve y aynı bölgelerde (kendi yarı sahası), z rakip yarı sahada oynuyor
    spots = {"x1": (10.0, 10.0), "x2": (20.0, 10.0), "y1": (11.0, 11.0), "y2": (21.0, 12.0),
             "z1": (90.0, 60.0), "z2": (95.0, 60.0)}  # fmt: skip
    ms = [
        _match(lineup_match, "m1", 0, "x", "z", spots),
        _match(lineup_match, "m2", 1, "y", "z", spots),
    ]
    vecs = style_vectors(ms)
    assert set(vecs) == {"x", "y", "z"}
    assert sum(vecs["x"][:24]) == pytest.approx(1.0)
    assert sum(vecs["x"][24:]) == 0.0  # savunma aksiyonu yok
    assert cosine(vecs["x"], vecs["y"]) > cosine(vecs["x"], vecs["z"])
    g = build("club_style", ms, k=1)
    assert not g.directed and {n.node_id for n in g.nodes} == {"x", "y", "z"}
    assert ("x", "y") in {(e.source, e.target) for e in g.edges}


def test_club_transfer_counts_and_cutoff() -> None:
    transfers = [
        Transfer(
            player_id="p1",
            from_team_id="a",
            to_team_id="b",
            date=date(2017, 8, 1),
            source="observed",
        ),  # fmt: skip
        Transfer(
            player_id="p2",
            from_team_id="a",
            to_team_id="b",
            date=date(2018, 1, 5),
            source="observed",
        ),  # fmt: skip
        Transfer(
            player_id="p3",
            from_team_id=None,
            to_team_id="c",
            date=date(2017, 8, 1),
            source="observed",
        ),  # fmt: skip
    ]
    g = build("club_transfer", [], transfers=transfers)
    assert [(e.source, e.target, e.weight) for e in g.edges] == [("a", "b", 2.0)]
    assert g.node_ids() == ["a", "b", "c"]
    cut = build("club_transfer", [], transfers=transfers, before=date(2018, 1, 1))
    assert [e.weight for e in cut.edges] == [1.0]
