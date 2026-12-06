"""Pazar varlıkları: transferler ve piyasa değerleri (sağlayıcıdan bağımsız)."""

from datetime import date as Date
from typing import Self

from pydantic import Field, model_validator

from nf_core.models.base import CanonicalModel


class Transfer(CanonicalModel):
    """Bir oyuncunun kulüp değişikliği. `from_team_id` None = kulüpsüz/bilinmeyen kaynak.

    `source`: veriyi üreten (ör. "transfermarkt", "observed" = maç verisinden türetilmiş).
    """

    player_id: str
    from_team_id: str | None
    to_team_id: str
    date: Date
    source: str
    fee_eur: float | None = Field(default=None, ge=0)
    market_value_eur: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _teams_differ(self) -> Self:
        if self.from_team_id == self.to_team_id:
            raise ValueError("transferde kaynak ve hedef kulüp aynı olamaz")
        return self


class MarketValue(CanonicalModel):
    player_id: str
    date: Date
    value_eur: float = Field(ge=0)
    team_id: str | None = None
