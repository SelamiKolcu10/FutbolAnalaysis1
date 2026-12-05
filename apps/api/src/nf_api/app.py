"""FastAPI uygulama fabrikası. Uçlar yalnızca isteği doğrular ve `nf_services`'i çağırır.

Kiracı şimdilik `X-Tenant-Id` başlığından gelir; kimlik doğrulama yok (açık karar, Faz 5b planı).
"""

from collections.abc import Callable, Sequence
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from nf_engines import PhaseGroup
from nf_services import (
    ImpactService,
    MetaOut,
    ProfileService,
    RoleProfileOut,
    SimilarityService,
    SimilarOut,
    TeamImpactOut,
    TeamOut,
    TeamService,
    meta,
)
from nf_storage.protocols import ResultStore

TENANT_PATTERN = r"^[A-Za-z0-9_-]+$"
StoreFactory = Callable[[str], ResultStore]


def create_app(
    store_for_tenant: StoreFactory,
    ping: Callable[[], bool] | None = None,
    cors_origins: Sequence[str] = (),
) -> FastAPI:
    app = FastAPI(title="netfootball API", version="0.7.0")
    if cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(cors_origins),
            allow_methods=["GET"],
            allow_headers=["X-Tenant-Id"],
        )

    def tenant_store(
        x_tenant_id: Annotated[str, Header(pattern=TENANT_PATTERN, max_length=64)],
    ) -> ResultStore:
        return store_for_tenant(x_tenant_id)

    Store = Annotated[ResultStore, Depends(tenant_store)]

    def profiles(store: Store) -> ProfileService:
        return ProfileService(store)

    Profiles = Annotated[ProfileService, Depends(profiles)]

    @app.get("/v1/health")
    def health(deep: bool = False) -> dict[str, str]:
        if not deep:
            return {"status": "ok"}
        healthy = ping() if ping is not None else True
        if not healthy:
            raise HTTPException(503, "sonuç deposuna ulaşılamıyor")
        return {"status": "ok", "store": "ok"}

    @app.get("/v1/meta")
    def get_meta() -> MetaOut:
        """Saha ölçüsü, bölge ızgarası ve faz grupları (kiracıdan bağımsız sabitler)."""
        return meta()

    @app.get("/v1/teams")
    def teams(store: Store) -> list[TeamOut]:
        return TeamService(store).list()

    @app.get("/v1/teams/{team_id}/profiles")
    def team_profiles(
        team_id: str,
        service: Profiles,
        phase_group: Annotated[PhaseGroup | None, Query()] = None,
    ) -> list[RoleProfileOut]:
        return service.team_profiles(team_id, phase_group)

    @app.get("/v1/teams/{team_id}/impact")
    def team_impact(team_id: str, store: Store) -> TeamImpactOut:
        """Giderse ne olur: düzenli oyuncuların simüle (yapısal) ve gözlenen (yokken) etkisi."""
        found = ImpactService(store).team_impact(team_id)
        if found is None:
            raise HTTPException(404, f"takım etki sonucu bulunamadı: {team_id}")
        return found

    @app.get("/v1/players/{player_id}/profiles")
    def player_profiles(player_id: str, service: Profiles) -> list[RoleProfileOut]:
        found = service.player_profiles(player_id)
        if not found:
            raise HTTPException(404, f"oyuncu profili bulunamadı: {player_id}")
        return found

    @app.get("/v1/players/{player_id}/similar")
    def player_similar(player_id: str, store: Store) -> list[SimilarOut]:
        """Benzer roller (kendi liginde, faz grubu başına). Uygun olmayan oyuncu (dakika az,
        kaleci) için boş liste; benzerlik transfer önerisi değildir."""
        return SimilarityService(store).player_similar(player_id)

    @app.get("/v1/players/{player_id}/similar/other-leagues")
    def player_similar_other_leagues(player_id: str, store: Store) -> list[SimilarOut]:
        """Diğer liglerde benzer roller (birleşik havuz, kendi ligi dışı; `competition_id` =
        görüntülenen lig). Uygun değilse boş liste; transfer önerisi değildir."""
        return SimilarityService(store).player_similar_other_leagues(player_id)

    return app
