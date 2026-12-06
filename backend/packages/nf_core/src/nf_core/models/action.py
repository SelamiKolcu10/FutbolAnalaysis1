"""Tek bir saha olayı. SPADL temelli; koordinatlar 105x68 m, hücum soldan sağa."""

from enum import StrEnum

from pydantic import Field

from nf_core.models.base import CanonicalModel
from nf_core.models.phase import Phase

PITCH_LENGTH = 105.0
PITCH_WIDTH = 68.0


class ActionType(StrEnum):
    PASS = "pass"
    CROSS = "cross"
    THROW_IN = "throw_in"
    FREEKICK_CROSSED = "freekick_crossed"
    FREEKICK_SHORT = "freekick_short"
    CORNER_CROSSED = "corner_crossed"
    CORNER_SHORT = "corner_short"
    TAKE_ON = "take_on"
    FOUL = "foul"
    TACKLE = "tackle"
    INTERCEPTION = "interception"
    SHOT = "shot"
    SHOT_PENALTY = "shot_penalty"
    SHOT_FREEKICK = "shot_freekick"
    KEEPER_SAVE = "keeper_save"
    KEEPER_CLAIM = "keeper_claim"
    KEEPER_PUNCH = "keeper_punch"
    KEEPER_PICK_UP = "keeper_pick_up"
    CLEARANCE = "clearance"
    BAD_TOUCH = "bad_touch"
    NON_ACTION = "non_action"
    DRIBBLE = "dribble"
    GOALKICK = "goalkick"


class ActionResult(StrEnum):
    FAIL = "fail"
    SUCCESS = "success"
    OFFSIDE = "offside"
    OWNGOAL = "owngoal"
    YELLOW_CARD = "yellow_card"
    RED_CARD = "red_card"


class BodyPart(StrEnum):
    FOOT = "foot"
    HEAD = "head"
    OTHER = "other"
    HEAD_OTHER = "head/other"
    FOOT_LEFT = "foot_left"
    FOOT_RIGHT = "foot_right"


class Action(CanonicalModel):
    action_id: int = Field(ge=0, description="Maç içinde artan sıra numarası")
    match_id: str
    period_id: int = Field(ge=1, le=5)
    time_seconds: float = Field(ge=0)
    team_id: str
    player_id: str | None
    action_type: ActionType
    result: ActionResult
    bodypart: BodyPart
    start_x: float = Field(ge=0, le=PITCH_LENGTH)
    start_y: float = Field(ge=0, le=PITCH_WIDTH)
    end_x: float = Field(ge=0, le=PITCH_LENGTH)
    end_y: float = Field(ge=0, le=PITCH_WIDTH)
    possession_id: int | None = None
    phase: Phase | None = None
    xt: float | None = None  # zenginleştirme: Expected Threat katkısı (nf_enrich.xt)
