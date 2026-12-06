import pytest
from pydantic import ValidationError

from nf_core import Action, Capability, FreezeFramePlayer, Match, MatchData

MATCH = Match(
    match_id="m1", competition_id="c1", season_id="s1", home_team_id="t1", away_team_id="t2"
)
CAPS = frozenset({Capability.EVENTS, Capability.FREEZE_FRAMES})


def _action(action_id: int) -> Action:
    return Action(
        action_id=action_id,
        match_id="m1",
        period_id=1,
        time_seconds=float(action_id),
        team_id="t1",
        player_id="p1",
        action_type="pass",
        result="success",
        bodypart="foot",
        start_x=10.0,
        start_y=10.0,
        end_x=20.0,
        end_y=20.0,
    )


def _ff(action_id: int = 0, **kw: object) -> FreezeFramePlayer:
    base: dict[str, object] = {
        "match_id": "m1",
        "action_id": action_id,
        "teammate": True,
        "actor": True,
        "keeper": False,
        "x": 10.0,
        "y": 10.0,
    }
    base.update(kw)
    return FreezeFramePlayer(**base)  # type: ignore[arg-type]


def test_freeze_frames_attach_to_actions() -> None:
    md = MatchData(
        match=MATCH,
        capabilities=CAPS,
        actions=(_action(0),),
        freeze_frames=(_ff(), _ff(actor=False)),
    )
    assert len(md.freeze_frames) == 2


def test_coordinates_must_be_on_pitch() -> None:
    with pytest.raises(ValidationError):
        _ff(x=106.0)
    with pytest.raises(ValidationError):
        _ff(y=-0.1)


def test_actor_must_be_teammate() -> None:
    with pytest.raises(ValidationError, match="aktör"):
        _ff(teammate=False, actor=True)


def test_freeze_frames_require_capability() -> None:
    with pytest.raises(ValidationError, match="freeze_frames"):
        MatchData(
            match=MATCH,
            capabilities=frozenset({Capability.EVENTS}),
            actions=(_action(0),),
            freeze_frames=(_ff(),),
        )


def test_freeze_frame_must_reference_existing_action() -> None:
    with pytest.raises(ValidationError, match="aksiyon"):
        MatchData(match=MATCH, capabilities=CAPS, actions=(_action(0),), freeze_frames=(_ff(5),))


def test_freeze_frame_must_belong_to_match() -> None:
    with pytest.raises(ValidationError, match="aynı maça"):
        MatchData(
            match=MATCH,
            capabilities=CAPS,
            actions=(_action(0),),
            freeze_frames=(_ff(match_id="m2"),),
        )


def test_player_id_is_optional_and_defaults_to_unknown() -> None:
    assert _ff().player_id is None
    assert _ff(player_id="p1").player_id == "p1"


def test_frame_player_must_be_in_lineup_when_lineup_known() -> None:
    from nf_core import Appearance

    caps = CAPS | {Capability.LINEUPS}
    app = Appearance(
        match_id="m1", team_id="t1", player_id="p1", is_starter=True, minute_in=0, minute_out=90
    )
    ok = MatchData(
        match=MATCH,
        capabilities=caps,
        appearances=(app,),
        actions=(_action(0),),
        freeze_frames=(_ff(player_id="p1"),),
    )
    assert ok.freeze_frames[0].player_id == "p1"
    with pytest.raises(ValidationError, match="kadro"):
        MatchData(
            match=MATCH,
            capabilities=caps,
            appearances=(app,),
            actions=(_action(0),),
            freeze_frames=(_ff(player_id="p9"),),
        )


def test_player_appears_at_most_once_per_frame() -> None:
    with pytest.raises(ValidationError, match="iki kez"):
        MatchData(
            match=MATCH,
            capabilities=CAPS,
            actions=(_action(0),),
            freeze_frames=(_ff(player_id="p1"), _ff(actor=False, player_id="p1")),
        )


def test_expanded_minutes_lives_in_core() -> None:
    from nf_core import expanded_minutes

    a = _action(0).model_copy(update={"time_seconds": 47 * 60.0})
    b = _action(1).model_copy(update={"period_id": 2, "time_seconds": 60.0})
    assert expanded_minutes([a, b]) == {0: 47.0, 1: 48.0}
