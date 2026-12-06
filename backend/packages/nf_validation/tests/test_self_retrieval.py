"""Kendi kendini bulma: sentetik ligde her oyuncu ikinci yarıda kendini ilk sırada bulmalı."""

from datetime import UTC, datetime, timedelta

import numpy as np
import pytest

from nf_core import Action, Appearance, Capability, Match, MatchData
from nf_engines import PhaseGroup
from nf_engines.similarity import SampleSpace
from nf_validation.self_retrieval import (
    RetrievalScore,
    compare,
    comparison_table,
    league_breakdown,
    league_diagnostic_table,
    markdown_table,
    ranks_of_self,
    score,
    self_retrieval,
    split_season,
)

# Her oyuncunun kendine özgü pas noktası; pas sıradaki oyuncunun noktasına gider.
SPOTS = {"p1": (10.0, 10.0), "p2": (40.0, 60.0), "p3": (70.0, 34.0), "p4": (95.0, 5.0)}
START = datetime(2017, 8, 1, tzinfo=UTC)


def _match(n: int) -> MatchData:
    players = list(SPOTS)
    actions = []
    for r in range(3):
        for i, pid in enumerate(players):
            nxt = SPOTS[players[(i + 1) % len(players)]]
            k = len(actions)
            actions.append(
                Action(
                    action_id=k,
                    match_id=f"m{n}",
                    period_id=1,
                    time_seconds=2.0 * k,
                    team_id="t1",
                    player_id=pid,
                    action_type="pass",  # type: ignore[arg-type]
                    result="success",  # type: ignore[arg-type]
                    bodypart="foot",
                    start_x=SPOTS[pid][0],
                    start_y=SPOTS[pid][1],
                    end_x=nxt[0],
                    end_y=nxt[1],
                    phase="attack",  # type: ignore[arg-type]
                    possession_id=r,
                )
            )
    apps = tuple(
        Appearance(
            match_id=f"m{n}", team_id="t1", player_id=p, is_starter=True, minute_in=0, minute_out=90
        )
        for p in players
    )
    return MatchData(
        match=Match(
            match_id=f"m{n}",
            competition_id="c",
            season_id="s",
            home_team_id="t1",
            away_team_id="t2",
            kickoff=START + timedelta(days=7 * n),
        ),
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=apps,
        actions=tuple(actions),
    )


@pytest.fixture
def season() -> list[MatchData]:
    return [_match(n) for n in (3, 0, 2, 1)]  # sıra bilerek karışık


def test_split_by_kickoff(season: list[MatchData]) -> None:
    first, second = split_season(season)
    assert [md.match.match_id for md in first] == ["m0", "m1"]
    assert [md.match.match_id for md in second] == ["m2", "m3"]


def test_every_method_retrieves_self(season: list[MatchData]) -> None:
    methods = ["simrank", "ppr", "stats_vector", "netmf"]
    scores = self_retrieval(season, methods, [PhaseGroup.IN_POSSESSION], min_minutes=90)
    assert [s.method for s in scores] == methods
    for s in scores:
        assert s.queries == 4 and s.candidates == 4
        assert s.hit_at[1] == 1.0 and s.mrr == 1.0, s
    table = markdown_table(scores)
    assert "Hit@10" in table and table.count("\n") == 1 + len(methods)


def test_min_minutes_filters_queries(season: list[MatchData]) -> None:
    scores = self_retrieval(season, ["simrank"], [PhaseGroup.IN_POSSESSION], min_minutes=200)
    assert scores[0].queries == 0 and scores[0].mrr == 0.0


def test_ties_count_against_us(season: list[MatchData]) -> None:
    first, second = split_season(season)
    space = SampleSpace({"h1": first, "h2": second}, PhaseGroup.IN_POSSESSION)
    flat = np.ones((len(space.keys), len(space.keys)))
    assert set(ranks_of_self(space, flat).values()) == {4}


def test_score() -> None:
    hits, mrr = score({"a": 1, "b": 2, "c": 10}, [1, 5])
    assert hits == {1: pytest.approx(1 / 3), 5: pytest.approx(2 / 3)}
    assert mrr == pytest.approx((1 + 0.5 + 0.1) / 3)


def _fake(method: str, ranks: dict[str, int]) -> RetrievalScore:
    hits, mrr = score(ranks, [1])
    return RetrievalScore(
        method=method,
        phase_group=PhaseGroup.IN_POSSESSION,
        queries=len(ranks),
        candidates=10,
        hit_at=hits,
        mrr=mrr,
        ranks=ranks,
    )


def test_compare_verdicts() -> None:
    players = [f"p{i}" for i in range(50)]
    good = _fake("simrank", dict.fromkeys(players, 1))
    bad = _fake("stats_vector", dict.fromkeys(players, 5))
    same = _fake("netmf", dict.fromkeys(players, 1))
    result = {
        c.baseline: c for c in compare([good, bad, same], "simrank", ["stats_vector", "netmf"])
    }
    assert result["stats_vector"].verdict == "better"
    assert result["stats_vector"].mrr_diff == pytest.approx(0.8)
    assert result["netmf"].verdict == "equal"
    reverse = compare([good, bad], "stats_vector", ["simrank"])
    assert reverse[0].verdict == "worse"
    assert "simrank − stats_vector" in comparison_table(
        compare([good, bad], "simrank", ["stats_vector"])
    )


def test_league_breakdown_restricts_ranks_and_measures_same_league_excess(
    season: list[MatchData],
) -> None:
    first, second = split_season(season)
    space = SampleSpace({"h1": first, "h2": second}, PhaseGroup.IN_POSSESSION)
    label = {"p1": "A", "p2": "A", "p3": "B", "p4": "B"}
    label_of = {k: label[space.player_of[k]] for k in space.keys}
    # düz benzerlik: eşitler aleyhe; havuzda 4, kendi ligine daraltınca 2 aday
    flat = np.ones((len(space.keys), len(space.keys)))
    within, _ = league_breakdown(space, flat, label_of)
    assert set(within.values()) == {2}
    # yalnız aynı oyuncu benzer: ilk 1 hep kendi liginden, beklenen pay 0.5 → fazla +0.5
    same_player = np.array(
        [[float(space.player_of[a] == space.player_of[b]) for b in space.keys] for a in space.keys]
    )
    within, excess = league_breakdown(space, same_player, label_of, k=1)
    assert set(within.values()) == {1}
    assert excess == pytest.approx(0.5)


def test_self_retrieval_reports_league_diagnostics_only_when_asked(season: list[MatchData]) -> None:
    plain = self_retrieval(season, ["stats_vector"], [PhaseGroup.IN_POSSESSION])
    assert plain[0].hit_at_within_league is None and plain[0].same_league_excess is None
    # tek lig: daraltma bir şey değiştirmez, fazla 0
    pooled = self_retrieval(
        season, ["stats_vector"], [PhaseGroup.IN_POSSESSION], league_of_team={"t1": "c"}
    )
    assert pooled[0].hit_at_within_league == pooled[0].hit_at
    assert pooled[0].same_league_excess == pytest.approx(0.0)
    assert "Kendi ligine daraltılmış" in league_diagnostic_table(pooled)
    assert league_diagnostic_table(plain) == ""
