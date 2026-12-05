"""Fit motoru: "Bu aday bizim boşluğumuza oturur mu?" — adayı hedef takımın ağına yerleştirir.

1. Hedef takımın faz grubu pas ağı (çekirdek kadro: ≥ `mapping_min_minutes` dk + giden) maç
   başı orana çevrilir (T). Giden oyuncu çıkarılır (T − d).
2. Adayın kaynak takımındaki (en çok dakika aldığı takım) pas bağlantıları 90 dk başına alınır ve
   gidenin maç başı dakika payıyla ölçeklenir (aday gidenin dakikalarını oynar).
3. Her eski takım arkadaşı x hedef kadroya eşlenir: x hedefte de varsa kendisine (kadro içi aday),
   yoksa bölge payı vektörü en yakın hedef oyuncuya (kosinüs). d ve adayın kendisi eşlenmez.
4. Toparlanma oranı (metrik başına) = (M(T − d + c) − M(T − d)) / (M(T) − M(T − d)); yalnızca
   giden çıkınca metrik ≥ `min_relative_gap` oranında düşüyorsa (aksi hâlde payda ≈ 0 ve oran
   kararsız). Skor = [0, 1]'e kırpılmış oranların ortalaması (fazlası ödüllendirilmez); hiçbir
   metrik düşmüyorsa 1.
5. d'nin en güçlü bağlantıları: adayın aynı oyuncuyla ağırlığı d'ninkinin ≥ yarısıysa onarılmış,
   değilse kopuk sayılır.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from pydantic import Field

from nf_core import DEFAULT_GRID, CanonicalModel, Capability, MatchData, PitchGrid, Provenance
from nf_engines.common import (
    PhaseGroup,
    PlayerSummary,
    data_version_of,
    engines,
    phases_of,
    team_matches,
)
from nf_engines.irreplaceability import TEAM_METRICS
from nf_graph.builders import build
from nf_graph.graph import Edge, Graph, Node
from nf_graph.transforms import remove_nodes

VERSION = "1.0.0"
NAME = "fit"
RESTORED_SHARE = 0.5


class FitRequest(CanonicalModel):
    target_team_id: str
    departing_player_id: str
    candidate_player_id: str
    phase_group: PhaseGroup = PhaseGroup.IN_POSSESSION
    metrics: tuple[str, ...] = tuple(TEAM_METRICS)
    # çıkarmanın metriği en az bu oranda düşürmesi gerekir; yoksa oran kararsızdır (payda ≈ 0)
    min_relative_gap: float = Field(default=0.02, ge=0)
    mapping_min_minutes: float = Field(default=270.0, ge=0)  # eşlenecek hedef oyuncu
    top_k: int = Field(default=3, ge=1)
    grid: PitchGrid = DEFAULT_GRID


class LinkWeight(CanonicalModel):
    player_id: str
    weight: float  # maç başı (yönsüz toplam) pas


class LinkChange(CanonicalModel):
    player_id: str
    departing_weight: float
    candidate_weight: float


class FitResult(CanonicalModel):
    target_team_id: str
    departing_player_id: str
    candidate_player_id: str
    source_team_id: str
    phase_group: PhaseGroup
    recovery: dict[str, float]  # yalnızca gidenin anlamlı düşürdüğü metrikler (ham oran)
    ignored_metrics: tuple[str, ...]  # giden çıkınca anlamlı düşmeyen metrikler
    score: float
    mapping: dict[str, str]  # adayın eski takım arkadaşı → hedef kadrodaki karşılığı
    formed_links: tuple[LinkWeight, ...]
    restored_links: tuple[LinkChange, ...]
    broken_links: tuple[LinkChange, ...]
    provenance: Provenance


def _scaled(graph: Graph, factor: float) -> Graph:
    return graph.model_copy(
        update={
            "edges": tuple(e.model_copy(update={"weight": e.weight * factor}) for e in graph.edges)
        }
    )


def _zone_vectors(
    matches: Sequence[MatchData], team: str, request: FitRequest
) -> dict[str, np.ndarray]:  # type: ignore[type-arg]
    g = build(
        "player_zone",
        matches,
        team_id=team,
        phases=phases_of(request.phase_group),
        grid=request.grid,
    )
    zones = {z: i for i, z in enumerate(request.grid.zones())}
    vectors: dict[str, np.ndarray] = {}  # type: ignore[type-arg]
    for e in g.edges:
        vectors.setdefault(e.source, np.zeros(len(zones)))[zones[e.target]] += e.weight
    return vectors


def _cos(a: np.ndarray, b: np.ndarray) -> float:  # type: ignore[type-arg]
    norm = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(a @ b / norm) if norm else 0.0


def _merged(graph: Graph, node: str) -> dict[str, float]:
    out: dict[str, float] = {}
    for e in graph.edges:
        if e.source == node:
            out[e.target] = out.get(e.target, 0.0) + e.weight
        elif e.target == node:
            out[e.source] = out.get(e.source, 0.0) + e.weight
    return out


@dataclass(frozen=True)
class Placement:
    """Yerleştirmenin ara ürünleri: maç başı hedef ağı, giden çıkmış ağ, aday eklenmiş ağ."""

    full: Graph
    without_departing: Graph
    with_candidate: Graph
    mapping: dict[str, str]
    source_team_id: str
    data_version: str


def placement(matches: Sequence[MatchData], request: FitRequest) -> Placement:
    """Adayı hedef ağa yerleştirir (modül belgesindeki 1–3. adımlar)."""
    target, d, c = request.target_team_id, request.departing_player_id, request.candidate_player_id
    phases = phases_of(request.phase_group)
    own = team_matches(matches, target)
    target_summary = PlayerSummary(own, team_id=target)
    if d not in target_summary.minutes:
        raise ValueError(f"giden oyuncu '{d}' hedef takımda ({target}) oynamamış")
    summary = PlayerSummary(matches)
    if c not in summary.team:
        raise ValueError(f"aday '{c}' maç verisinde oynamamış")
    source = target if c in target_summary.minutes else summary.team[c]

    # çekirdek ağ: eşleme eşiğini geçen oyuncular + giden (+ kadro içi aday). Birkaç dakikalık
    # yedekler yalnızca giden üzerinden bağlı kalıp ağı "koparabilir"; ölçümü bozmasınlar.
    core = set(target_summary.eligible(request.mapping_min_minutes)) | {d}
    if c in target_summary.minutes:
        core.add(c)
    season = build("pass_network", own, team_id=target, phases=phases)
    season = remove_nodes(season, [n for n in season.node_ids() if n not in core])
    full = _scaled(season, 1.0 / len(own))
    without_d = remove_nodes(full, [d]) if d in full.node_ids() else full
    base = remove_nodes(without_d, [c]) if c in without_d.node_ids() else without_d

    source_own = own if source == target else team_matches(matches, source)
    source_minutes = PlayerSummary(source_own, team_id=source).minutes.get(c, 0.0)
    source_graph = build("pass_network", source_own, team_id=source, phases=phases)
    # aday gidenin dakika payıyla oynar: 90 dk başı oranı × gidenin maç başı dakika payı
    d_share = target_summary.minutes[d] / (90.0 * len(own))
    scale = 90.0 / source_minutes * d_share if source_minutes else 0.0

    pool = [
        p
        for p in target_summary.eligible(request.mapping_min_minutes)
        if p not in (d, c) and p in base.node_ids()
    ]
    target_vectors = _zone_vectors(own, target, request)
    source_vectors = (
        target_vectors if source == target else _zone_vectors(source_own, source, request)
    )
    mapping: dict[str, str] = {}
    empty = np.zeros(len(request.grid.zones()))

    def map_player(x: str) -> str | None:
        if x in (d, c):
            return None
        if x not in mapping:
            if x in base.node_ids() and x in target_summary.minutes:
                mapping[x] = x
            elif pool and x in source_vectors:
                mapping[x] = max(
                    pool,
                    key=lambda y: (_cos(source_vectors[x], target_vectors.get(y, empty)), y),
                )
            else:
                return None
        return mapping[x]

    added: dict[tuple[str, str], float] = {}
    for e in source_graph.edges:
        if c not in (e.source, e.target) or e.source == e.target:
            continue
        other = e.target if e.source == c else e.source
        y = map_player(other)
        if y is None:
            continue
        key = (c, y) if e.source == c else (y, c)
        added[key] = added.get(key, 0.0) + e.weight * scale
    with_c = base.model_copy(
        update={
            "nodes": base.nodes + (Node(node_id=c, kind="player"),),
            "edges": base.edges
            + tuple(Edge(source=s, target=t, weight=w) for (s, t), w in sorted(added.items())),
        }
    )
    return Placement(
        full=full,
        without_departing=without_d,
        with_candidate=with_c,
        mapping=dict(sorted(mapping.items())),
        source_team_id=source,
        data_version=data_version_of(list(own) + list(source_own)),
    )


@engines.register(NAME, requires={Capability.EVENTS, Capability.LINEUPS}, version=VERSION)
def fit(matches: Sequence[MatchData], request: FitRequest) -> FitResult:
    target, d, c = request.target_team_id, request.departing_player_id, request.candidate_player_id
    placed = placement(matches, request)
    full, without_d, with_c = placed.full, placed.without_departing, placed.with_candidate

    recovery: dict[str, float] = {}
    ignored: list[str] = []
    for name in request.metrics:
        fn = TEAM_METRICS[name]
        before, after_removal, after = fn(full), fn(without_d), fn(with_c)
        gap = before - after_removal
        if before and gap > request.min_relative_gap * abs(before):
            recovery[name] = (after - after_removal) / gap
        else:
            ignored.append(name)
    # boşluk yoksa onarılacak bir şey de yok: skor 1
    score = float(np.mean([min(max(v, 0.0), 1.0) for v in recovery.values()])) if recovery else 1.0

    d_links = sorted(_merged(full, d).items(), key=lambda kv: (-kv[1], kv[0]))
    c_links = _merged(with_c, c)
    restored: list[LinkChange] = []
    broken: list[LinkChange] = []
    for partner, weight in d_links[: request.top_k]:
        if partner == c:
            continue
        change = LinkChange(
            player_id=partner, departing_weight=weight, candidate_weight=c_links.get(partner, 0.0)
        )
        (restored if change.candidate_weight >= RESTORED_SHARE * weight else broken).append(change)
    formed = sorted(c_links.items(), key=lambda kv: (-kv[1], kv[0]))[: request.top_k]

    return FitResult(
        target_team_id=target,
        departing_player_id=d,
        candidate_player_id=c,
        source_team_id=placed.source_team_id,
        phase_group=request.phase_group,
        recovery=recovery,
        ignored_metrics=tuple(ignored),
        score=score,
        mapping=placed.mapping,
        formed_links=tuple(LinkWeight(player_id=p, weight=w) for p, w in formed),
        restored_links=tuple(restored),
        broken_links=tuple(broken),
        provenance=Provenance(
            data_version=placed.data_version,
            algorithm=NAME,
            algorithm_version=VERSION,
            params=request.model_dump(mode="json"),
        ),
    )
