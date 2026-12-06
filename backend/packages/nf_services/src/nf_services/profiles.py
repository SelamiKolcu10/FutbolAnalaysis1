"""Rol profilleri: sonuç katmanındaki `role_profiles` koleksiyonunu (`nf_pipelines.build_profiles`)
tipli olarak sunar."""

from typing import Any

from nf_engines import PhaseGroup
from nf_engines.role import RoleProfile
from nf_storage.protocols import ResultStore

COLLECTION = "role_profiles"


class RoleProfileOut(RoleProfile):
    """API yanıtı: motor çıktısı + görüntü adı ve köken (veri ve algoritma sürümü)."""

    player_name: str
    player_short_name: str | None = None  # saha etiketi için görüntü adı (örn. "M. Salah")
    data_version: str
    algorithm_version: str
    provenance_key: str


class ProfileService:
    def __init__(self, store: ResultStore) -> None:
        self.store = store

    def _read(self, where: dict[str, Any]) -> list[RoleProfileOut]:
        return [RoleProfileOut.model_validate(r) for r in self.store.read(COLLECTION, where)]

    def team_profiles(
        self, team_id: str, phase_group: PhaseGroup | None = None
    ) -> list[RoleProfileOut]:
        """Takımın profilleri; faz grubu içinde PageRank'e göre azalan."""
        where: dict[str, Any] = {"team_id": team_id}
        if phase_group is not None:
            where["phase_group"] = phase_group.value
        order = list(PhaseGroup)
        return sorted(
            self._read(where),
            key=lambda p: (order.index(p.phase_group), -p.pagerank, p.player_id),
        )

    def player_profiles(self, player_id: str) -> list[RoleProfileOut]:
        """Oyuncunun tüm faz grubu (ve takım) profilleri."""
        order = list(PhaseGroup)
        return sorted(
            self._read({"player_id": player_id}),
            key=lambda p: (order.index(p.phase_group), p.team_id),
        )
