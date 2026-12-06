"""Takım listesi ve istemcinin saha çizimi için ihtiyaç duyduğu sabitler (ızgara, saha ölçüsü).

`teams` koleksiyonu `nf_pipelines.build_profiles` tarafından rol profilleriyle birlikte yazılır.
"""

from pydantic import BaseModel

from nf_core import DEFAULT_GRID
from nf_core.models.action import PITCH_LENGTH, PITCH_WIDTH
from nf_engines import PhaseGroup
from nf_storage.protocols import ResultStore

COLLECTION = "teams"


class TeamOut(BaseModel):
    team_id: str
    name: str
    competition_id: str
    competition_name: str
    country: str | None = None  # kanonik `Competition.country` (örn. "Germany"); Faz 5g öncesi yok
    season: str
    players: int  # profili olan farklı oyuncu sayısı
    # Görsel kimlik (Faz 9): kısa kod + kulüp renkleri "#rrggbb"; Faz 9 öncesi satırlarda yok.
    code: str | None = None
    primary_color: str | None = None
    secondary_color: str | None = None


class TeamService:
    def __init__(self, store: ResultStore) -> None:
        self.store = store

    def list(self) -> list[TeamOut]:
        teams = [TeamOut.model_validate(r) for r in self.store.read(COLLECTION)]
        return sorted(teams, key=lambda t: (t.name, t.team_id))


class PitchOut(BaseModel):
    length: float
    width: float


class GridOut(BaseModel):
    columns: int  # boyuna; sütun 0 kendi kalesi (kanonik yön: soldan sağa hücum)
    rows: int


class MetaOut(BaseModel):
    """`zone_share` sırası: sütun dış döngü, satır iç döngü (`z{sütun}_{satır}`)."""

    pitch: PitchOut
    grid: GridOut
    phase_groups: list[PhaseGroup]


def meta() -> MetaOut:
    return MetaOut(
        pitch=PitchOut(length=PITCH_LENGTH, width=PITCH_WIDTH),
        grid=GridOut(columns=DEFAULT_GRID.columns, rows=DEFAULT_GRID.rows),
        phase_groups=list(PhaseGroup),
    )
