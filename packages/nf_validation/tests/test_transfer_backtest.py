"""Transfer backtest: pencereden önce t'de hub d, s'de aynı işi yapan c var. Pencerede d gider,
c t'ye gelir. Sistem kesme anında d'nin yerine c'yi ilk sırada önermeli."""

from datetime import UTC, datetime
from typing import Any

import pytest

from nf_core import MatchData
from nf_validation.transfer_backtest import transfer_backtest, window_moves

SPOTS = {
    "a": (20.0, 30.0),
    "s1": (21.0, 31.0),
    "u1": (22.0, 30.0),
    "d": (50.0, 30.0),
    "c": (51.0, 31.0),
    "x": (52.0, 30.0),
    "c2": (100.0, 60.0),
    "b": (85.0, 30.0),
    "s2": (86.0, 31.0),
    "u2": (86.0, 30.0),
    "o1": (50.0, 60.0),
    "o2": (60.0, 60.0),
}
OPP = [("o1", 0, 90, "MD"), ("o2", 0, 90, "MD")]
AS_OF = datetime(2017, 8, 6, tzinfo=UTC)  # gün 5


def _hub(team: str, left: str, mid: str, right: str) -> tuple[Any, Any]:
    lineup = [(left, 0, 90, "DF"), (mid, 0, 90, "MD"), (right, 0, 90, "FW")]
    return lineup, [[left, mid, right, mid, left]] * 4


@pytest.fixture
def league(lineup_match: Any) -> list[MatchData]:
    before = {
        "t": _hub("t", "a", "d", "b"),
        "s": _hub("s", "s1", "c", "s2"),
        "u": (
            [("u1", 0, 90, "DF"), ("c2", 0, 90, "MD"), ("u2", 0, 90, "FW")],
            [["u1", "u2", "u1"]] * 4 + [["u1", "c2"]],
        ),
    }
    after = {"t": _hub("t", "a", "c", "b"), "s": _hub("s", "s1", "x", "s2"), "u": before["u"]}
    ms = []
    for phase, teams, day0 in (("p", before, 0), ("q", after, 10)):
        for i in range(2):
            for k, (team, (lineup, chains)) in enumerate(teams.items()):
                ms.append(
                    lineup_match(
                        f"{phase}{team}{i}",
                        day0 + 3 * i + k / 10,
                        team,
                        "o",
                        {team: lineup, "o": OPP},
                        {team: chains, "o": [["o1", "o2"]]},
                        spots=SPOTS,
                    )
                )
    return ms


def test_window_moves(league: list[MatchData]) -> None:
    arrivals, departures = window_moves(league, as_of=AS_OF, min_minutes_before=90)
    assert [(a.player_id, a.from_team_id, a.to_team_id) for a in arrivals] == [("c", "s", "t")]
    assert arrivals[0].minutes_before == 180
    assert {(d.team_id, d.player_id) for d in departures} == {("t", "d"), ("s", "c")}


def test_backtest_ranks_real_signing_and_scores_fit(league: list[MatchData]) -> None:
    bt = transfer_backtest(league, as_of=AS_OF, min_minutes_before=90, mapping_min_minutes=90)
    assert [q.framing for q in bt.queries] == ["departure", "need"]
    for q in bt.queries:
        assert (q.team_id, q.departing_player_id, q.best_arrival) == ("t", "d", "c")
        assert q.recommendation_rank == 1 and q.similarity_rank == 1
    assert bt.summary["departure_recommendation_hit@5"] == 1.0
    assert bt.summary["need_similarity_mrr"] == 1.0
    (arr,) = bt.arrivals
    assert arr.slot_player_id == "d" and arr.fit_score > 0.9
    assert arr.minutes_share_after == pytest.approx(1.0)
    assert arr.pagerank_rel_after > 1.0  # yeni takımında hub


def test_need_slot_uses_only_position(league: list[MatchData]) -> None:
    from nf_validation.backtest import history
    from nf_validation.transfer_backtest import Departure, need_slot

    arrivals, _ = window_moves(league, as_of=AS_OF, min_minutes_before=90)
    past = history(league, AS_OF)
    gone = [Departure(team_id="t", player_id=p, minutes_before=180) for p in ("a", "d")]
    assert need_slot(arrivals[0], gone, past, 90) == "d"  # c MD: MD ayrılan d
    # MD ayrılan yoksa o mevkide en çok dakikalı düzenli oyuncu (yine d)
    assert need_slot(arrivals[0], gone[:1], past, 90) == "d"
    assert need_slot(arrivals[0], [], past, 9999) is None


def test_fine_position_narrows_pool_and_keeps_signing(league: list[MatchData]) -> None:
    kw: dict[str, Any] = {"as_of": AS_OF, "min_minutes_before": 90, "mapping_min_minutes": 90}
    coarse = transfer_backtest(league, **kw)
    fine = transfer_backtest(league, position_level="fine", **kw)
    for qc, qf in zip(coarse.queries, fine.queries, strict=True):
        assert qf.pool_size < qc.pool_size  # kenardaki MD'ler (c2, o1, o2) havuzdan çıkar
        assert qf.best_arrival == "c" and qf.recommendation_rank == 1
    assert fine.position_level == "fine" and coarse.position_level == "coarse"
