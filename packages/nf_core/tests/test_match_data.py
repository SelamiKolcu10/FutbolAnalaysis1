import pytest
from pydantic import ValidationError

from nf_core import Action, Appearance, Capability, Match, MatchData

MATCH = Match(
    match_id="m1", competition_id="c1", season_id="s1", home_team_id="t1", away_team_id="t2"
)
EVENTS = frozenset({Capability.EVENTS})


def _action(action_id: int, **kw: object) -> Action:
    base: dict[str, object] = {
        "action_id": action_id,
        "match_id": "m1",
        "period_id": 1,
        "time_seconds": float(action_id),
        "team_id": "t1",
        "player_id": "p1",
        "action_type": "pass",
        "result": "success",
        "bodypart": "foot",
        "start_x": 10.0,
        "start_y": 10.0,
        "end_x": 20.0,
        "end_y": 20.0,
    }
    base.update(kw)
    return Action(**base)  # type: ignore[arg-type]


def _app(**kw: object) -> Appearance:
    base: dict[str, object] = {
        "match_id": "m1",
        "team_id": "t1",
        "player_id": "p1",
        "is_starter": True,
        "minute_in": 0,
        "minute_out": 90,
    }
    base.update(kw)
    return Appearance(**base)  # type: ignore[arg-type]


def test_valid_match_data() -> None:
    md = MatchData(
        match=MATCH,
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=(_app(),),
        actions=(_action(0), _action(1)),
    )
    assert len(md.actions) == 2


def test_actions_require_events_capability() -> None:
    with pytest.raises(ValidationError, match="events"):
        MatchData(match=MATCH, capabilities=frozenset(), actions=(_action(0),))


def test_appearances_require_lineups_capability() -> None:
    with pytest.raises(ValidationError, match="lineups"):
        MatchData(match=MATCH, capabilities=EVENTS, appearances=(_app(),))


def test_records_must_belong_to_same_match() -> None:
    with pytest.raises(ValidationError, match="aynı maç"):
        MatchData(match=MATCH, capabilities=EVENTS, actions=(_action(0, match_id="m2"),))


def test_team_must_be_in_match() -> None:
    with pytest.raises(ValidationError, match="takım"):
        MatchData(match=MATCH, capabilities=EVENTS, actions=(_action(0, team_id="t9"),))


def test_action_ids_strictly_increasing() -> None:
    with pytest.raises(ValidationError, match="artan"):
        MatchData(match=MATCH, capabilities=EVENTS, actions=(_action(1), _action(1)))
