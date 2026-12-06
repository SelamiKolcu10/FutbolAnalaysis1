"""Maç sonrası raporu: sezon tabanına göre sapma, öne çıkan oyuncular."""

import pytest

from nf_core import Action, Appearance, Capability, Match, MatchData
from nf_engines.match_report import MatchReportRequest, match_report, match_reports


def _match(mid: str, day: int, passes: int, xt_p2: float = 0.01) -> MatchData:
    actions = []
    for i in range(passes):
        passer = "p1" if i % 2 == 0 else "p2"
        actions.append(
            Action(
                action_id=len(actions),
                match_id=mid,
                period_id=1,
                time_seconds=float(len(actions)),
                team_id="t1",
                player_id=passer,
                action_type="pass",
                result="success",
                bodypart="foot",
                start_x=40.0,
                start_y=30.0,
                end_x=50.0,
                end_y=30.0,
                xt=xt_p2 if passer == "p2" else 0.001,
                possession_id=0,
            )
        )
    for kind in ("pass", "shot"):
        actions.append(
            Action(
                action_id=len(actions),
                match_id=mid,
                period_id=1,
                time_seconds=float(len(actions)),
                team_id="t2",
                player_id="q1",
                action_type=kind,
                result="success",
                bodypart="foot",
                start_x=90.0,
                start_y=34.0,
                end_x=100.0,
                end_y=34.0,
                possession_id=1,
            )
        )
    apps = tuple(
        Appearance(
            match_id=mid, team_id=t, player_id=p, is_starter=True, minute_in=0, minute_out=90
        )
        for p, t in (("p1", "t1"), ("p2", "t1"), ("q1", "t2"))
    )
    from datetime import UTC, datetime

    return MatchData(
        match=Match(
            match_id=mid,
            competition_id="c",
            season_id="s",
            home_team_id="t1",
            away_team_id="t2",
            kickoff=datetime(2024, 1, day, tzinfo=UTC),
            home_score=2,
            away_score=1,
        ),
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=apps,
        actions=tuple(actions),
    )


@pytest.fixture
def season() -> list[MatchData]:
    return [_match(f"m{i}", i, n) for i, n in enumerate((8, 9, 10, 11, 12), start=1)] + [
        _match("m6", 6, 30, xt_p2=0.05)
    ]


def test_indicators_against_own_season(season: list[MatchData]) -> None:
    r = match_report(season, MatchReportRequest(match_id="m6", team_id="t1"))
    ind = {i.key: i for i in r.indicators}
    assert list(ind) == ["passes", "action_share", "xt", "shots", "pass_efficiency", "press_chains"]
    passes = ind["passes"]
    assert (passes.value, passes.season_mean, passes.n_matches) == (30.0, 10.0, 5)
    assert passes.z == pytest.approx(20 / passes.season_sd)  # type: ignore[operator]
    assert "passes" in r.notable
    assert ind["shots"].value == 0.0
    assert (r.opponent_id, r.home, r.goals_for, r.goals_against) == ("t2", True, 2, 1)


def test_standouts_and_hub(season: list[MatchData]) -> None:
    r = match_report(season, MatchReportRequest(match_id="m6", team_id="t1"))
    assert [s.player_id for s in r.standouts] == ["p2", "p1"]
    assert r.standouts[0].xt == pytest.approx(15 * 0.05)
    assert r.standouts[0].passes == 15
    assert r.hub_player_id in {"p1", "p2"}


def test_xt_counts_successful_moves_only(season: list[MatchData]) -> None:
    md = season[-1]
    failed = md.actions[0].model_copy(
        update={"action_id": len(md.actions), "result": "fail", "xt": -0.5}
    )
    season[-1] = md.model_copy(update={"actions": (*md.actions, failed)})
    r = match_report(season, MatchReportRequest(match_id="m6", team_id="t1"))
    xt = next(i for i in r.indicators if i.key == "xt")
    assert xt.value == pytest.approx(15 * 0.05 + 15 * 0.001)


def test_too_few_other_matches_leaves_z_undefined(season: list[MatchData]) -> None:
    r = match_report(season[2:], MatchReportRequest(match_id="m6", team_id="t1"))
    assert all(i.z is None for i in r.indicators) and r.notable == ()


def test_unknown_match_or_team_rejected(season: list[MatchData]) -> None:
    with pytest.raises(ValueError, match="maç"):
        match_report(season, MatchReportRequest(match_id="m9", team_id="t1"))
    with pytest.raises(ValueError, match="takım"):
        match_report(season, MatchReportRequest(match_id="m6", team_id="t9"))


def test_batch_equals_single_reports(season: list[MatchData]) -> None:
    batch = match_reports(season)
    assert len(batch) == 2 * len(season)
    for r in batch:
        single = match_report(season, MatchReportRequest(match_id=r.match_id, team_id=r.team_id))
        assert r == single


def test_windows_split_xt_and_passes_by_15_minutes(season: list[MatchData]) -> None:
    md = season[-1]
    # m6: 30 pas, saniye 0..29 → hepsi ilk dönemde; bir pası 80. dakikaya taşı
    moved = md.actions[0].model_copy(update={"time_seconds": 80 * 60.0})
    season[-1] = md.model_copy(update={"actions": (*md.actions[1:], moved)})
    season[-1] = season[-1].model_copy(
        update={"actions": tuple(sorted(season[-1].actions, key=lambda a: a.action_id))}
    )
    r = match_report(season, MatchReportRequest(match_id="m6", team_id="t1"))
    assert [(w.start, w.end) for w in r.windows] == [
        (0, 15),
        (15, 30),
        (30, 45),
        (45, 60),
        (60, 75),
        (75, 90),
        (90, None),
    ]
    assert r.windows[0].passes == 29 and r.windows[5].passes == 1
    assert r.windows[5].xt == pytest.approx(0.001)  # p1'in pası
    assert sum(w.passes for w in r.windows) == 30
