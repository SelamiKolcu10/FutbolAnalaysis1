"""Takip verisi (SkillCorner, Metrica, Second Spectrum türü): karede oyuncuların ve topun konumu.

Her satır bir karedeki tek nesnedir; `player_id` None ise toptur. Koordinatlar **maç
çerçevesindedir**: ev sahibi iki dönemde de soldan sağa hücum eder, y = 0 ev sahibinin sağ taç
çizgisi, saha 105 × 68 m. Karede iki takım birlikte olduğu için olaylardaki "her takım kendi
çerçevesinde" kuralı yerine tek çerçeve kullanılır; deplasman takımının kendi çerçevesi için
x → 105 − x, y → 68 − y.
"""

from typing import Self

from pydantic import Field, model_validator

from nf_core.models.action import PITCH_LENGTH, PITCH_WIDTH
from nf_core.models.base import CanonicalModel


class TrackingPoint(CanonicalModel):
    match_id: str
    frame: int = Field(ge=0)  # sağlayıcının kare numarası
    period_id: int = Field(ge=1, le=5)
    time_seconds: float = Field(ge=0)  # dönem içi saniye (`Action` ile aynı)
    player_id: str | None  # None = top
    team_id: str | None
    x: float = Field(ge=0, le=PITCH_LENGTH)
    y: float = Field(ge=0, le=PITCH_WIDTH)
    detected: bool  # görüntüde algılandı mı (yoksa sağlayıcı tahmini)
    possession_team_id: str | None = None

    @model_validator(mode="after")
    def _ball_or_player(self) -> Self:
        if self.player_id is None and self.team_id is not None:
            raise ValueError("top satırının takımı olamaz")
        if self.player_id is not None and self.team_id is None:
            raise ValueError("oyuncu satırının takımı olmalı")
        return self

    @property
    def is_ball(self) -> bool:
        return self.player_id is None
