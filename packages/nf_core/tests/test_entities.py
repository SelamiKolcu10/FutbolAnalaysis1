import pytest
from pydantic import ValidationError

from nf_core import Appearance, Match, Player


def _match(**kw: object) -> Match:
    base: dict[str, object] = {
        "match_id": "m1",
        "competition_id": "c1",
        "season_id": "s1",
        "home_team_id": "t1",
        "away_team_id": "t2",
    }
    base.update(kw)
    return Match(**base)  # type: ignore[arg-type]


def _app(**kw: object) -> Appearance:
    base: dict[str, object] = {
        "match_id": "m1",
        "team_id": "t1",
        "player_id": "p1",
        "is_starter": True,
        "minute_in": 0,
        "minute_out": 67,
    }
    base.update(kw)
    return Appearance(**base)  # type: ignore[arg-type]


def test_external_ids_map_provider_to_id() -> None:
    p = Player(player_id="p1", name="Arda", external_ids={"wyscout": "123", "transfermarkt": "9"})
    assert p.external_ids["wyscout"] == "123"


def test_models_are_frozen() -> None:
    p = Player(player_id="p1", name="Arda")
    with pytest.raises(ValidationError):
        p.name = "X"  # type: ignore[misc]


def test_unknown_fields_rejected() -> None:
    with pytest.raises(ValidationError):
        Player(player_id="p1", name="Arda", wyscout_id="1")  # type: ignore[call-arg]


def test_match_home_and_away_must_differ() -> None:
    with pytest.raises(ValidationError, match="ev sahibi ve deplasman"):
        _match(away_team_id="t1")


def test_appearance_minutes() -> None:
    assert _app().minutes_played == 67


def test_appearance_out_before_in_rejected() -> None:
    with pytest.raises(ValidationError):
        _app(is_starter=False, minute_in=70, minute_out=60)
