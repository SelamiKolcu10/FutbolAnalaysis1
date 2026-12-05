"""Senaryo ("giderse ne olur?"): sonuç katmanındaki `impacts` koleksiyonunu
(`nf_pipelines.build_profiles`) takım görünümü olarak sunar.

Simüle etki yapısal bağımlılıktır (oyuncu sezon pas ağından çıkarılınca metriğin göreli düşüşü);
gözlenen etki oyuncunun gerçekten yok olduğu maçlardan, maç sayısıyla birlikte okunmalıdır
(Faz 3: ikisi arasında Spearman ≈ +0.16). İkisi tek skora indirgenmez.
"""

from typing import Any

from pydantic import BaseModel

from nf_engines import PhaseGroup
from nf_engines.irreplaceability import TEAM_METRICS, PlayerImpact
from nf_storage.protocols import ResultStore

COLLECTION = "impacts"


class PlayerImpactOut(PlayerImpact):
    player_name: str
    player_short_name: str | None = None


class TeamImpactOut(BaseModel):
    team_id: str
    phase_group: PhaseGroup
    metrics: list[str]  # motorun TEAM_METRICS sırası
    baseline: dict[str, float]  # takımın sezon ağında metrik değerleri
    players: list[PlayerImpactOut]  # düzenli oyuncular, ada göre (sıralama istemcide, metriğe göre)
    data_version: str
    algorithm_version: str


class ImpactService:
    def __init__(self, store: ResultStore) -> None:
        self.store = store

    def team_impact(
        self, team_id: str, phase_group: PhaseGroup = PhaseGroup.IN_POSSESSION
    ) -> TeamImpactOut | None:
        rows = self.store.read(COLLECTION, {"team_id": team_id, "phase_group": phase_group.value})
        if not rows:
            return None
        first = rows[0]
        baseline: dict[str, float] = dict(first["baseline"])
        players = sorted(
            (PlayerImpactOut.model_validate(_player_fields(r)) for r in rows),
            key=lambda p: (p.player_name, p.player_id),
        )
        return TeamImpactOut(
            team_id=team_id,
            phase_group=phase_group,
            metrics=[m for m in TEAM_METRICS if m in baseline],
            baseline=baseline,
            players=players,
            data_version=first["data_version"],
            algorithm_version=first["algorithm_version"],
        )


def _player_fields(row: dict[str, Any]) -> dict[str, Any]:
    keys = ("player_id", "player_name", "player_short_name", "simulated", "observed")
    return {k: row.get(k) for k in keys}
