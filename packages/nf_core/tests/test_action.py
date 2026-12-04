import pytest
from pydantic import ValidationError

from nf_core import PITCH_LENGTH, PITCH_WIDTH, Action, ActionResult, ActionType, BodyPart, Phase


def _action(**kw: object) -> Action:
    base: dict[str, object] = {
        "action_id": 0,
        "match_id": "m1",
        "period_id": 1,
        "time_seconds": 12.5,
        "team_id": "t1",
        "player_id": "p1",
        "action_type": "pass",
        "result": "success",
        "bodypart": "foot",
        "start_x": 52.5,
        "start_y": 34.0,
        "end_x": 70.0,
        "end_y": 20.0,
    }
    base.update(kw)
    return Action(**base)  # type: ignore[arg-type]


def test_pitch_is_105_by_68() -> None:
    assert (PITCH_LENGTH, PITCH_WIDTH) == (105.0, 68.0)


def test_action_parses_spadl_names() -> None:
    a = _action()
    assert a.action_type is ActionType.PASS
    assert a.result is ActionResult.SUCCESS
    assert a.bodypart is BodyPart.FOOT
    assert a.phase is None and a.possession_id is None


@pytest.mark.parametrize("field,value", [("start_x", 105.1), ("end_y", -0.1), ("start_y", 68.5)])
def test_coordinates_must_be_on_pitch(field: str, value: float) -> None:
    with pytest.raises(ValidationError):
        _action(**{field: value})


def test_unknown_action_type_rejected() -> None:
    with pytest.raises(ValidationError):
        _action(action_type="backheel_magic")


def test_phase_values() -> None:
    assert {p.value for p in Phase} == {
        "build_up",
        "attack",
        "defence",
        "transition_to_attack",
        "transition_to_defence",
        "set_piece",
    }
    assert _action(phase="set_piece").phase is Phase.SET_PIECE
