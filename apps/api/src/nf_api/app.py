"""FastAPI uygulama fabrikası. Uçlar yalnızca isteği doğrular ve `nf_services`'i çağırır.

Kiracı şimdilik `X-Tenant-Id` başlığından gelir; kimlik doğrulama yok (açık karar, Faz 5b planı).
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query

from nf_engines import PhaseGroup
from nf_services import ProfileService, RoleProfileOut
from nf_storage.protocols import ResultStore

TENANT_PATTERN = r"^[A-Za-z0-9_-]+$"
StoreFactory = Callable[[str], ResultStore]


def create_app(store_for_tenant: StoreFactory, ping: Callable[[], bool] | None = None) -> FastAPI:
    app = FastAPI(title="netfootball API", version="0.1.0")

    def profiles(
        x_tenant_id: Annotated[str, Header(pattern=TENANT_PATTERN, max_length=64)],
    ) -> ProfileService:
        return ProfileService(store_for_tenant(x_tenant_id))

    Profiles = Annotated[ProfileService, Depends(profiles)]

    @app.get("/v1/health")
    def health(deep: bool = False) -> dict[str, str]:
        if not deep:
            return {"status": "ok"}
        healthy = ping() if ping is not None else True
        if not healthy:
            raise HTTPException(503, "sonuç deposuna ulaşılamıyor")
        return {"status": "ok", "store": "ok"}

    @app.get("/v1/teams/{team_id}/profiles")
    def team_profiles(
        team_id: str,
        service: Profiles,
        phase_group: Annotated[PhaseGroup | None, Query()] = None,
    ) -> list[RoleProfileOut]:
        return service.team_profiles(team_id, phase_group)

    @app.get("/v1/players/{player_id}/profiles")
    def player_profiles(player_id: str, service: Profiles) -> list[RoleProfileOut]:
        found = service.player_profiles(player_id)
        if not found:
            raise HTTPException(404, f"oyuncu profili bulunamadı: {player_id}")
        return found

    return app
