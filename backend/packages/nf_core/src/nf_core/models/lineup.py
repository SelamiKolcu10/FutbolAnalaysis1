from typing import Self

from pydantic import Field, model_validator

from nf_core.models.base import CanonicalModel


class Appearance(CanonicalModel):
    """Bir oyuncunun bir maçta sahada kaldığı dakika aralığı."""

    match_id: str
    team_id: str
    player_id: str
    is_starter: bool
    minute_in: int = Field(ge=0)
    minute_out: int = Field(ge=0)
    position: str | None = None

    @model_validator(mode="after")
    def _out_after_in(self) -> Self:
        if self.minute_out < self.minute_in:
            raise ValueError("çıkış dakikası giriş dakikasından önce olamaz")
        return self

    @property
    def minutes_played(self) -> int:
        return self.minute_out - self.minute_in
