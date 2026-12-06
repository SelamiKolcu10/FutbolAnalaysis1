import pytest

from nf_core import Action, Appearance, Capability, Match, MatchData
from nf_validation.synergy_effect import TeamTimeline, pair_effect, rank_correlation


def _md(
    mid: str, spans: dict[str, tuple[int, int]], xt_minutes: list[tuple[float, float]]
) -> MatchData:
    actions = tuple(
        Action(
            action_id=i,
            match_id=mid,
            period_id=1,
            time_seconds=minute * 60,
            team_id="t1",
            player_id="a",
            action_type="pass",
            result="success",
            bodypart="foot",
            start_x=50.0,
            start_y=30.0,
            end_x=60.0,
            end_y=30.0,
            xt=xt,
        )
        for i, (minute, xt) in enumerate(sorted(xt_minutes))
    )
    apps = tuple(
        Appearance(
            match_id=mid, team_id="t1", player_id=p, is_starter=s == 0, minute_in=s, minute_out=e
        )
        for p, (s, e) in spans.items()
    )
    return MatchData(
        match=Match(
            match_id=mid, competition_id="c", season_id="s", home_team_id="t1", away_team_id="t2"
        ),
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=apps,
        actions=actions,
    )


def test_together_and_apart_minutes_and_xt() -> None:
    # a 0–90, b 0–60: birlikte 60 dk (xT 0.6), ayrı 30 dk (yalnız a; xT 0.1)
    md = _md("m1", {"a": (0, 90), "b": (0, 60)}, [(10, 0.3), (50, 0.3), (70, 0.1), (89.9, 0.0)])
    tl = TeamTimeline([md], "t1")
    e = pair_effect(tl, ("a", "b"), score=0.8)
    assert (e.together_minutes, e.apart_minutes) == (60.0, 30.0)
    assert e.together_xt90 == pytest.approx(0.6 * 90 / 60)
    assert e.apart_xt90 == pytest.approx(0.1 * 90 / 30)
    assert e.effect == pytest.approx(0.9 - 0.3)


def test_failed_moves_do_not_count() -> None:
    md = _md("m1", {"a": (0, 90), "b": (0, 90)}, [(10, 0.3)])
    failed = md.actions[0].model_copy(
        update={"action_id": 1, "result": "fail", "time_seconds": 1200.0, "xt": -0.5}
    )
    md = md.model_copy(update={"actions": (*md.actions, failed)})
    e = pair_effect(TeamTimeline([md], "t1"), ("a", "b"), score=0.5)
    assert e.together_xt90 == pytest.approx(0.3)
    assert e.apart_minutes == 0.0


def test_rank_correlation_with_bootstrap() -> None:
    rho, low, high = rank_correlation([(i, 2 * i) for i in range(30)])
    assert rho == pytest.approx(1.0) and low > 0.9 and high == pytest.approx(1.0)
