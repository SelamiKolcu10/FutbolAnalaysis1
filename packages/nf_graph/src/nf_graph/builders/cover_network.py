"""CoverNetwork (kimliksiz, Faz 6f): A rakibe çıktığında bıraktığı alan örtüldü mü, nereden?

360 karelerinde takım arkadaşlarının kimliği güvenilir çıkarılamıyor (Faz 6e kuralı geçmedi), bu
yüzden örten oyuncu anonimdir: kenar A → örtenin bulunduğu saha bölgesi. A (savunma aksiyonunun
aktörü) gözlenir. docs/plans/2026-12-06-faz6f-cover-network.md

Örtme noktası: A'dan kendi kale merkezine doğru `cover_back_m` geride. En yakın görünen takım
arkadaşı (aktör ve kaleci hariç) `cover_radius_m` içindeyse çıkış örtülü. Görünmeyen oyuncu örtmüyor
sayılır (görüş alanı saklanmıyor → ihtiyatlı yön).
"""

import math
import statistics
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from nf_core import (
    DEFAULT_GRID,
    PITCH_WIDTH,
    ActionType,
    Capability,
    FreezeFramePlayer,
    MatchData,
    Phase,
    PitchGrid,
)
from nf_graph.builders.common import builders, make_card, sorted_actions
from nf_graph.graph import Edge, Graph, Node

VERSION = "1.0.0"

ENGAGEMENT_TYPES = frozenset(
    {ActionType.TACKLE, ActionType.INTERCEPTION, ActionType.FOUL, ActionType.CLEARANCE}
)
COVER_BACK_M = 8.0
COVER_RADIUS_M = 6.0
MIN_GOAL_DISTANCE_M = 12.0
_OWN_GOAL = (0.0, PITCH_WIDTH / 2)
_GOALKEEPER = "GK"


@dataclass(frozen=True)
class Engagement:
    match_id: str
    action_id: int
    team_id: str
    player_id: str
    x: float  # çıkış konumu, takımın çerçevesinde
    y: float
    covered: bool
    distance: float | None  # örtme noktasına en yakın görünen takım arkadaşı (yoksa None)
    cover_zone: str | None  # örtülüyse örtenin bölgesi


def _cover_point(x: float, y: float, back: float) -> tuple[float, float]:
    gx, gy = _OWN_GOAL
    d = math.dist((x, y), _OWN_GOAL)
    return (x + (gx - x) * back / d, y + (gy - y) * back / d)


def cover_engagements(
    md: MatchData,
    team_id: str | None = None,
    *,
    cover_back_m: float = COVER_BACK_M,
    cover_radius_m: float = COVER_RADIUS_M,
    min_goal_distance_m: float = MIN_GOAL_DISTANCE_M,
    grid: PitchGrid = DEFAULT_GRID,
) -> list[Engagement]:
    """Maçtaki çıkışlar (`team_id` verilirse yalnız o takımın)."""
    frames: dict[int, list[FreezeFramePlayer]] = defaultdict(list)
    for f in md.freeze_frames:
        frames[f.action_id].append(f)
    keepers = {p.player_id for p in md.appearances if p.position == _GOALKEEPER}
    result: list[Engagement] = []
    for a in sorted_actions(md):
        if (
            a.action_type not in ENGAGEMENT_TYPES
            or a.player_id is None
            or a.player_id in keepers
            or (team_id is not None and a.team_id != team_id)
        ):
            continue
        rows = frames.get(a.action_id, [])
        actor = next((f for f in rows if f.actor), None)
        if actor is None or math.dist((actor.x, actor.y), _OWN_GOAL) < min_goal_distance_m:
            continue
        cx, cy = _cover_point(actor.x, actor.y, cover_back_m)
        mates = [f for f in rows if f.teammate and not f.actor and not f.keeper]
        nearest = min(mates, key=lambda f: math.dist((f.x, f.y), (cx, cy)), default=None)
        distance = math.dist((nearest.x, nearest.y), (cx, cy)) if nearest else None
        covered = distance is not None and distance <= cover_radius_m
        result.append(
            Engagement(
                match_id=md.match.match_id,
                action_id=a.action_id,
                team_id=a.team_id,
                player_id=a.player_id,
                x=actor.x,
                y=actor.y,
                covered=covered,
                distance=distance,
                cover_zone=grid.zone_of(nearest.x, nearest.y) if covered and nearest else None,
            )
        )
    return result


@builders.register(
    "cover_network",
    requires={Capability.EVENTS, Capability.LINEUPS, Capability.FREEZE_FRAMES},
    version=VERSION,
)
def build_cover_network(
    matches: Sequence[MatchData],
    *,
    team_id: str,
    phases: Iterable[Phase] = (),
    cover_back_m: float = COVER_BACK_M,
    cover_radius_m: float = COVER_RADIUS_M,
    min_goal_distance_m: float = MIN_GOAL_DISTANCE_M,
    grid: PitchGrid = DEFAULT_GRID,
) -> Graph:
    """İki parçalı: oyuncu (çıkan) → bölge (örten anonim takım arkadaşının yeri), ağırlık = örtülü
    çıkış sayısı. Oyuncu öznitelikleri: çıkış, örtülü, oran, medyan örtme uzaklığı.

    `phases` çıkış aksiyonunun fazına uygulanır (boş = tümü)."""
    phase_set = frozenset(phases)
    by_player: dict[str, list[Engagement]] = defaultdict(list)
    weights: dict[tuple[str, str], float] = defaultdict(float)
    for md in matches:
        phase_of = {a.action_id: a.phase for a in md.actions}
        for e in cover_engagements(
            md,
            team_id,
            cover_back_m=cover_back_m,
            cover_radius_m=cover_radius_m,
            min_goal_distance_m=min_goal_distance_m,
            grid=grid,
        ):
            if phase_set and phase_of[e.action_id] not in phase_set:
                continue
            by_player[e.player_id].append(e)
            if e.cover_zone is not None:
                weights[(e.player_id, e.cover_zone)] += 1.0

    nodes = []
    for pid in sorted(by_player):
        es = by_player[pid]
        covered = sum(e.covered for e in es)
        distances = [e.distance for e in es if e.distance is not None]
        nodes.append(
            Node(
                node_id=pid,
                kind="player",
                attrs={
                    "engagements": len(es),
                    "covered": covered,
                    "cover_rate": covered / len(es),
                    "median_cover_distance": statistics.median(distances) if distances else None,
                },
            )
        )
    zones = sorted({z for _, z in weights})
    nodes += [Node(node_id=z, kind="zone") for z in zones]
    return Graph(
        card=make_card(
            "cover_network",
            VERSION,
            matches,
            team_id,
            phase_set,
            params={
                "cover_back_m": cover_back_m,
                "cover_radius_m": cover_radius_m,
                "min_goal_distance_m": min_goal_distance_m,
                "grid": f"{grid.columns}x{grid.rows}",
            },
        ),
        nodes=tuple(nodes),
        edges=tuple(Edge(source=s, target=t, weight=w) for (s, t), w in sorted(weights.items())),
    )
