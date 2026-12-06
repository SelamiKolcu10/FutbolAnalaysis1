"""FastAPI uygulama fabrikası. Uçlar yalnızca isteği doğrular ve `nf_services`'i çağırır.

Kimlik doğrulama (Faz 5j): `Authorization: Bearer <erişim anahtarı>`; kiracı anahtardan çıkar,
istemci kiracı seçemez. `/v1/health` ve `/v1/meta` anahtarsızdır.
"""

from collections.abc import Callable, Sequence
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from nf_engines import PhaseGroup
from nf_services import (
    ImpactService,
    MatchReportOut,
    MatchService,
    MatchSummaryOut,
    MetaOut,
    ProfileService,
    ReportService,
    RoleProfileOut,
    SessionOut,
    SimilarityService,
    SimilarOut,
    SourceService,
    SourcesOut,
    TeamImpactOut,
    TeamOut,
    TeamReportOut,
    TeamService,
    meta,
)
from nf_storage.protocols import ResultStore

StoreFactory = Callable[[str], ResultStore]
Authenticate = Callable[[str | None], SessionOut | None]  # ör. `AuthService.authenticate`

_bearer = HTTPBearer(auto_error=False, description="Kiracı erişim anahtarı (`nf_…`)")


def create_app(
    store_for_tenant: StoreFactory,
    authenticate: Authenticate,
    ping: Callable[[], bool] | None = None,
    cors_origins: Sequence[str] = (),
) -> FastAPI:
    app = FastAPI(title="netfootball API", version="0.12.0")
    if cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(cors_origins),
            allow_methods=["GET"],
            allow_headers=["Authorization"],
        )

    def session(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    ) -> SessionOut:
        found = authenticate(credentials.credentials if credentials else None)
        if found is None:
            detail = (
                "erişim anahtarı gerekli (Authorization: Bearer <anahtar>)"
                if credentials is None
                else "erişim anahtarı geçersiz veya iptal edilmiş"
            )
            raise HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})
        return found

    Session = Annotated[SessionOut, Depends(session)]

    def tenant_store(current: Session) -> ResultStore:
        return store_for_tenant(current.tenant_id)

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

    @app.get("/v1/me")
    def me(current: Session) -> SessionOut:
        """Anahtarın bağlı olduğu kiracı ve etiket (istemci girişte anahtarı bununla doğrular)."""
        return current

    @app.get("/v1/sources")
    def sources(store: Store) -> SourcesOut:
        """Kiracının sonuçlarını üreten veri setleri ve lisansları; `summary` sonuçların miras
        aldığı birleşik kısıtlardır (en kısıtlayıcı izin kazanır, atıflar birleşir)."""
        return SourceService(store).sources()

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
    def team_impact(
        team_id: str,
        store: Store,
        phase_group: Annotated[PhaseGroup, Query()] = PhaseGroup.IN_POSSESSION,
    ) -> TeamImpactOut:
        """Giderse ne olur: düzenli oyuncuların simüle (yapısal) ve gözlenen (yokken) etkisi.
        `in_possession`: pas ağı; `out_of_possession`: pres zinciri (savunma vazgeçilmezliği)."""
        found = ImpactService(store).team_impact(team_id, phase_group)
        if found is None:
            raise HTTPException(404, f"takım etki sonucu bulunamadı: {team_id}")
        return found

    @app.get("/v1/teams/{team_id}/report")
    def team_report(team_id: str, store: Store) -> TeamReportOut:
        """Rakip raporu: oyunu kuranlar, tehlike yaratanlar, baskıyı başlatanlar, hücum ve savunma
        bağımlılığı, en güçlü pas bağlantısı (mevcut sonuçlardan derlenir)."""
        found = ReportService(store).team_report(team_id)
        if found is None:
            raise HTTPException(404, f"takım raporu bulunamadı: {team_id}")
        return found

    @app.get("/v1/teams/{team_id}/matches")
    def team_matches(team_id: str, store: Store) -> list[MatchSummaryOut]:
        """Takımın maç sonrası raporu olan maçları, yeniden eskiye (rapor yoksa boş liste)."""
        return MatchService(store).team_matches(team_id)

    @app.get("/v1/matches/{match_id}/report")
    def match_report(match_id: str, store: Store) -> MatchReportOut:
        """Maç sonrası raporu: iki takımın göstergeleri, kendi sezon tabanlarına göre sapma."""
        found = MatchService(store).match_report(match_id)
        if found is None:
            raise HTTPException(404, f"maç raporu bulunamadı: {match_id}")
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
