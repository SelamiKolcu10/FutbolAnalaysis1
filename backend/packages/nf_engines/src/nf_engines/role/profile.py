"""RoleProfile motoru: "Bu oyuncu takımda ne iş görüyor?" — faz grubuna göre sabit yapılı profil.

Kaynaklar (hepsi aynı faz filtresiyle):
- bölge payları ve ortalama konum: `player_zone` (pas başlangıcı + pas alma + savunma aksiyonu;
  aynı temaslar)
- merkezilikler, en güçlü bağlantılar, üçgenler: `pass_network`
- pres: `defensive_chain` (çıkış = baskı yaptı ve arkadaşı kazandı, giriş = baskı sonrası kazandı)
- hacim ve xT: oyuncunun faz içindeki aksiyonları. `xt_per90` standart tanımdır (başarısız
  hareket 0); nf_enrich'in başarısız harekete verdiği −başlangıç cezası `xt_net_per90`'dadır.
Sayılar oyuncunun takımdaki toplam dakikasına göre 90 dakikaya normalize edilir.
"""

from collections.abc import Sequence

from pydantic import Field

from nf_core import (
    DEFAULT_GRID,
    ActionResult,
    CanonicalModel,
    Capability,
    MatchData,
    PitchGrid,
    Provenance,
)
from nf_engines.common import (
    PhaseGroup,
    PlayerSummary,
    data_version_of,
    engines,
    per90,
    phases_of,
    team_matches,
)
from nf_graph.builders import build
from nf_graph.metrics import compute
from nf_graph.metrics.motifs import top_links, triangles_of

VERSION = "1.2.0"
NAME = "role_profile"


class RoleRequest(CanonicalModel):
    team_id: str
    phase_group: PhaseGroup
    min_minutes: float = Field(default=0.0, ge=0)
    top_k: int = Field(default=3, ge=1)
    grid: PitchGrid = DEFAULT_GRID


class Link(CanonicalModel):
    player_id: str
    weight: float


class Triangle(CanonicalModel):
    players: tuple[str, str]
    intensity: float


class RoleProfile(CanonicalModel):
    player_id: str
    team_id: str
    phase_group: PhaseGroup
    position: str | None
    minutes: float
    actions_per90: float
    zone_share: tuple[float, ...]  # RoleResult.zones sırasıyla; toplam 1 (aksiyon yoksa 0)
    # bölge paylarıyla aynı temasların ortalama konumu (kanonik koordinat); temas yoksa None.
    # Varsayılan None: alan 1.2.0'da eklendi, eski sonuç satırları geçerli kalır.
    avg_x: float | None = None
    avg_y: float | None = None
    pagerank: float
    hub: float
    authority: float
    betweenness: float
    clustering: float
    top_links: tuple[Link, ...]
    triangles: tuple[Triangle, ...]
    press_out_per90: float
    press_in_per90: float
    xt_per90: float  # standart xT: yalnızca başarılı hareketler (Singh, socceraction)
    xt_net_per90: float  # başarısız hareketin −başlangıç cezası dahil (nf_enrich.xt ham değeri)


class RoleResult(CanonicalModel):
    team_id: str
    phase_group: PhaseGroup
    zones: tuple[str, ...]
    profiles: tuple[RoleProfile, ...]
    provenance: Provenance


def _coord(value: object) -> float | None:
    return float(value) if isinstance(value, int | float) else None


@engines.register(NAME, requires={Capability.EVENTS, Capability.LINEUPS}, version=VERSION)
def role_profiles(matches: Sequence[MatchData], request: RoleRequest) -> RoleResult:
    team = request.team_id
    own = team_matches(matches, team)
    phases = phases_of(request.phase_group)
    summary = PlayerSummary(own, team_id=team)
    players = summary.eligible(request.min_minutes)
    zones = request.grid.zones()

    passes = build("pass_network", own, team_id=team, phases=phases)
    centrality = {
        name: compute(name, passes) if passes.edges else {}
        for name in ("pagerank", "hub", "authority", "betweenness", "local_clustering")
    }

    zone_graph = build("player_zone", own, team_id=team, phases=phases, grid=request.grid)
    zone_counts: dict[str, dict[str, float]] = {}
    for e in zone_graph.edges:
        zone_counts.setdefault(e.source, {})[e.target] = e.weight
    location = {n.node_id: n.attrs for n in zone_graph.nodes if n.kind == "player"}

    chain = build("defensive_chain", own, team_id=team, phases=phases)
    press_out: dict[str, float] = {}
    press_in: dict[str, float] = {}
    for e in chain.edges:
        press_out[e.source] = press_out.get(e.source, 0.0) + e.weight
        press_in[e.target] = press_in.get(e.target, 0.0) + e.weight

    volume: dict[str, int] = {}
    xt: dict[str, float] = {}
    xt_net: dict[str, float] = {}
    for md in own:
        for a in md.actions:
            if a.team_id == team and a.player_id is not None and a.phase in phases:
                volume[a.player_id] = volume.get(a.player_id, 0) + 1
                value = a.xt or 0.0
                xt_net[a.player_id] = xt_net.get(a.player_id, 0.0) + value
                if a.result is ActionResult.SUCCESS:
                    xt[a.player_id] = xt.get(a.player_id, 0.0) + value

    profiles = []
    for pid in players:
        minutes = summary.minutes[pid]
        counts = zone_counts.get(pid, {})
        total = sum(counts.values())
        share = tuple(counts.get(z, 0.0) / total if total else 0.0 for z in zones)
        where = location.get(pid, {})
        profiles.append(
            RoleProfile(
                player_id=pid,
                team_id=team,
                phase_group=request.phase_group,
                position=summary.position.get(pid),
                minutes=minutes,
                actions_per90=per90(volume.get(pid, 0), minutes),
                zone_share=share,
                avg_x=_coord(where.get("x")),
                avg_y=_coord(where.get("y")),
                pagerank=centrality["pagerank"].get(pid, 0.0),
                hub=centrality["hub"].get(pid, 0.0),
                authority=centrality["authority"].get(pid, 0.0),
                betweenness=centrality["betweenness"].get(pid, 0.0),
                clustering=centrality["local_clustering"].get(pid, 0.0),
                top_links=tuple(
                    Link(player_id=n, weight=w) for n, w in top_links(passes, pid, request.top_k)
                ),
                triangles=tuple(
                    Triangle(players=(b, c), intensity=s)
                    for b, c, s in triangles_of(passes, pid, request.top_k)
                ),
                press_out_per90=per90(press_out.get(pid, 0.0), minutes),
                press_in_per90=per90(press_in.get(pid, 0.0), minutes),
                xt_per90=per90(xt.get(pid, 0.0), minutes),
                xt_net_per90=per90(xt_net.get(pid, 0.0), minutes),
            )
        )

    return RoleResult(
        team_id=team,
        phase_group=request.phase_group,
        zones=tuple(zones),
        profiles=tuple(profiles),
        provenance=Provenance(
            data_version=data_version_of(own),
            algorithm=NAME,
            algorithm_version=VERSION,
            params=request.model_dump(mode="json"),
        ),
    )
