import pytest
from pydantic import ValidationError

from nf_core import Appearance, Capability, Match, MatchData, TrackingPoint

MATCH = Match(
    match_id="m1", competition_id="c1", season_id="s1", home_team_id="t1", away_team_id="t2"
)
CAPS = frozenset({Capability.LINEUPS, Capability.TRACKING})
APPS = (
    Appearance(
        match_id="m1", team_id="t1", player_id="p1", is_starter=True, minute_in=0, minute_out=90
    ),
)


def _pt(**kw: object) -> TrackingPoint:
    base: dict[str, object] = {
        "match_id": "m1",
        "frame": 10,
        "period_id": 1,
        "time_seconds": 1.0,
        "player_id": "p1",
        "team_id": "t1",
        "x": 50.0,
        "y": 30.0,
        "detected": True,
        "possession_team_id": "t1",
    }
    base.update(kw)
    return TrackingPoint(**base)  # type: ignore[arg-type]


def test_ball_row_has_no_player_or_team() -> None:
    ball = _pt(player_id=None, team_id=None)
    assert ball.is_ball
    assert not _pt().is_ball
    with pytest.raises(ValidationError, match="top"):
        _pt(player_id=None)  # takımı olan top satırı olamaz
    with pytest.raises(ValidationError, match="takım"):
        _pt(team_id=None)  # takımsız oyuncu satırı olamaz


def test_coordinates_on_pitch() -> None:
    with pytest.raises(ValidationError):
        _pt(x=105.5)
    with pytest.raises(ValidationError):
        _pt(time_seconds=-1.0)


def test_match_data_tracking_rules() -> None:
    md = MatchData(match=MATCH, capabilities=CAPS, appearances=APPS, tracking=(_pt(),))
    assert len(md.tracking) == 1
    with pytest.raises(ValidationError, match="tracking"):
        MatchData(match=MATCH, capabilities=frozenset({Capability.LINEUPS}), tracking=(_pt(),))
    with pytest.raises(ValidationError, match="aynı maça"):
        MatchData(match=MATCH, capabilities=CAPS, tracking=(_pt(match_id="m2"),))
    with pytest.raises(ValidationError, match="oynamıyor"):
        MatchData(match=MATCH, capabilities=CAPS, tracking=(_pt(team_id="t9"),))
    with pytest.raises(ValidationError, match="kadro"):
        MatchData(match=MATCH, capabilities=CAPS, appearances=APPS, tracking=(_pt(player_id="p9"),))
