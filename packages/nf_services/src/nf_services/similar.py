"""Benzer roller: sonuç katmanındaki `similar` ve `similar_other_leagues` koleksiyonlarını
(`nf_pipelines.build_profiles`) tipli olarak sunar. `similar`: havuz oyuncunun kendi ligi (Faz 5h
karar kuralı); `similar_other_leagues`: birleşik havuzda kendi ligi dışındakiler (Faz 5i)."""

from pydantic import BaseModel

from nf_engines import PhaseGroup
from nf_storage.protocols import ResultStore

COLLECTION = "similar"
OTHER_LEAGUES = "similar_other_leagues"


class SimilarPlayerOut(BaseModel):
    rank: int  # 1 = en benzer
    player_id: str
    team_id: str
    player_name: str
    player_short_name: str | None = None
    score: float  # normalize SimRank; kalibre değil, yüzde olarak gösterilmez (Faz 2)


class SimilarOut(BaseModel):
    player_id: str
    # `similar`: havuzun ligi; `similar_other_leagues`: dışlanan (görüntülenen) lig. Lig
    # değiştiren oyuncu her ligde ayrı satır alır.
    competition_id: str | None = None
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
        return self._read(COLLECTION, player_id)

    def player_similar_other_leagues(self, player_id: str) -> list[SimilarOut]:
        """Oyuncunun kendi ligi dışındaki en benzer oyuncular (faz grubu ve görüntülenen lig
        başına); uygun değilse ya da tek lig yayınlandıysa boş."""
        return self._read(OTHER_LEAGUES, player_id)

    def _read(self, collection: str, player_id: str) -> list[SimilarOut]:
        order = list(PhaseGroup)
        found = [
            SimilarOut.model_validate(r)
            for r in self.store.read(collection, {"player_id": player_id})
        ]
        return sorted(found, key=lambda s: (order.index(s.phase_group), s.competition_id or ""))
