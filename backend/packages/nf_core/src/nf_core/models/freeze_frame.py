"""Donmuş kare (StatsBomb 360 türü): aksiyon anında görünen oyuncuların konumu.

Her satır karedeki bir oyuncudur. Sağlayıcı kimlik vermez (anonim); `player_id` türetilmiş bir
alandır (zenginleştirme: `nf_enrich.frame_identity`), bilinmiyorsa None. `teammate`, aksiyonu yapan
takıma göredir. Koordinatlar aksiyonu yapan takımın kanonik çerçevesindedir: o takım soldan
sağa hücum eder, y = 0 sağ taç çizgisi (`Action` ile aynı).
"""

from typing import Self

from pydantic import Field, model_validator

from nf_core.models.action import PITCH_LENGTH, PITCH_WIDTH
from nf_core.models.base import CanonicalModel


class FreezeFramePlayer(CanonicalModel):
    match_id: str
    action_id: int = Field(ge=0)
    teammate: bool
    actor: bool
    keeper: bool
    x: float = Field(ge=0, le=PITCH_LENGTH)
    y: float = Field(ge=0, le=PITCH_WIDTH)
    player_id: str | None = None  # zenginleştirme: çapa (aktör/kaleci) veya çıkarılan kimlik

    @model_validator(mode="after")
    def _actor_is_teammate(self) -> Self:
        if self.actor and not self.teammate:
            raise ValueError("aktör, aksiyonu yapan takımdan olmalı")
        return self
