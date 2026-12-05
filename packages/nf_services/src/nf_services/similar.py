"""Benzer roller: sonuç katmanındaki `similar` koleksiyonunu (`nf_pipelines.build_profiles`)
tipli olarak sunar. Havuz oyuncunun kendi ligidir (Faz 5h karar kuralı)."""

from pydantic import BaseModel

from nf_engines import PhaseGroup
from nf_storage.protocols import ResultStore

COLLECTION = "similar"


class SimilarPlayerOut(BaseModel):
    rank: int  # 1 = en benzer
    player_id: str
    team_id: str
    player_name: str
    player_short_name: str | None = None
    score: float  # normalize SimRank; kalibre değil, yüzde olarak gösterilmez (Faz 2)


class SimilarOut(BaseModel):
    player_id: str
    competition_id: str | None = None  # havuzun ligi; lig değiştiren oyuncu her ligde ayrı
    phase_group: PhaseGroup
    method: str
    ranking: list[SimilarPlayerOut]
    data_version: str
    algorithm_version: str
    provenance_key: str


class SimilarityService:
    def __init__(self, store: ResultStore) -> None:
        self.store = store

    def player_similar(self, player_id: str) -> list[SimilarOut]:
        """Oyuncunun faz grubu (ve havuz ligi) başına benzerleri; uygun değilse (dakika az,
        kaleci) boş."""
        order = list(PhaseGroup)
        found = [
            SimilarOut.model_validate(r)
            for r in self.store.read(COLLECTION, {"player_id": player_id})
        ]
        return sorted(found, key=lambda s: (order.index(s.phase_group), s.competition_id or ""))
