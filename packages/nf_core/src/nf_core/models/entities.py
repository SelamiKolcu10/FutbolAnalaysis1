"""Kimlik ve üst veri varlıkları. `external_ids`: sağlayıcı adı -> o sağlayıcıdaki kimlik."""

from datetime import date, datetime
from typing import Self

from pydantic import Field, model_validator

from nf_core.models.base import CanonicalModel


class Competition(CanonicalModel):
    competition_id: str
    name: str
    country: str | None = None
    external_ids: dict[str, str] = Field(default_factory=dict)


class Season(CanonicalModel):
    season_id: str
    competition_id: str
    name: str
    external_ids: dict[str, str] = Field(default_factory=dict)


class Team(CanonicalModel):
    team_id: str
    name: str
    external_ids: dict[str, str] = Field(default_factory=dict)


class Player(CanonicalModel):
    player_id: str
    name: str
    short_name: str | None = None  # sağlayıcının görüntü adı (örn. "M. Salah"); tam ad `name`
    birth_date: date | None = None
    external_ids: dict[str, str] = Field(default_factory=dict)


class Match(CanonicalModel):
    match_id: str
    competition_id: str
    season_id: str
    home_team_id: str
    away_team_id: str
    kickoff: datetime | None = None
    home_score: int | None = Field(default=None, ge=0)
    away_score: int | None = Field(default=None, ge=0)
    external_ids: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _teams_differ(self) -> Self:
        if self.home_team_id == self.away_team_id:
            raise ValueError("ev sahibi ve deplasman takımı aynı olamaz")
        return self
