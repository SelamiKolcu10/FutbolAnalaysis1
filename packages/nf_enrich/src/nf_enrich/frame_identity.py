"""360 donmuş karelerinde oyuncu kimliği çıkarımı (docs/plans/2026-12-06-faz6e-360-kimlik.md).

Sağlayıcı karedeki oyuncuları anonim verir. Çapalar gözlenir: aktör satırı aksiyonun oyuncusu,
`keeper` satırı o takımın sahadaki kalecisi. Diğer satırlar, her kare × takım için sahadaki
adaylara Macar algoritmasıyla atanır; maliyet = oyuncunun maç içi konum öncülüne (aksiyon
başlangıçlarının ortalaması, topa sahip / sahip değil ayrı) Öklid uzaklığı. `prior_shift` varyantı
takımın ötelenmesini (top tarafına kayma) eşleşmiş çiftlerin ortalama kalıntısıyla izler. `track`
buna nedensel zaman izlemeyi ekler: yakın geçmişte (≤ 3 sn) görülen oyuncunun beklenen konumu son
konumuna doğru çekilir.
"""

import math
from collections import defaultdict
from collections.abc import Iterable, Sequence
from enum import StrEnum

import numpy as np
import numpy.typing as npt
from scipy.optimize import linear_sum_assignment

from nf_core import (
    PITCH_LENGTH,
    PITCH_WIDTH,
    Action,
    Appearance,
    Capability,
    FreezeFramePlayer,
    MatchData,
    Phase,
)
from nf_enrich.registry import enrichers

VERSION = "1.0.0"

SHRINK_K = 3.0  # öncülün mevki ortalamasına büzülmesi: sahte gözlem sayısı
LINEUP_TOLERANCE_MIN = 1.0  # kadro dakikaları tam sayıya yuvarlı → ±1 dk aday penceresi
SHIFT_ITERATIONS = 3
TRACK_WINDOW_S = 3.0  # bu süreden eski konum izlemede kullanılmaz
TRACK_TAU_S = 2.0  # izleme ağırlığı w = exp(−Δt / τ)
_REGULAR_PERIOD_MINUTES = (45.0, 45.0, 15.0, 15.0)
_OUT_OF_POSSESSION = frozenset({Phase.DEFENCE, Phase.TRANSITION_TO_DEFENCE})
_GOALKEEPER = "GK"
_CENTRE = (PITCH_LENGTH / 2, PITCH_WIDTH / 2)

Vec = npt.NDArray[np.float64]


class IdentityVariant(StrEnum):
    PRIOR = "prior"
    PRIOR_SHIFT = "prior_shift"
    TRACK = "track"


# oyuncu → (dönem, dönem içi sn, kendi takımının çerçevesinde konum)
_Tracks = dict[str, tuple[int, float, Vec]]


def expanded_minutes(actions: Iterable[Action]) -> dict[int, float]:
    """Aksiyon → önceki dönemlerin oynanan süresini içeren maç dakikası (adaptör kuralı: dönem
    uzunluğu son aksiyondan; penaltı dönemi 5 sayılmaz)."""
    actions = list(actions)
    length: dict[int, float] = {}
    for a in actions:
        length[a.period_id] = max(length.get(a.period_id, 0.0), a.time_seconds / 60)
    offset: dict[int, float] = {}
    total = 0.0
    for period in range(1, 6):
        offset[period] = total
        if period in length:
            total += length[period]
        elif period <= len(_REGULAR_PERIOD_MINUTES) and any(p > period for p in length):
            total += _REGULAR_PERIOD_MINUTES[period - 1]
    return {a.action_id: offset[a.period_id] + a.time_seconds / 60 for a in actions}


def _in_possession(action: Action) -> bool:
    return action.phase not in _OUT_OF_POSSESSION


class _Priors:
    """Oyuncu başına, kendi takımının hücum çerçevesinde, durum (sahip / değil) başına konum öncülü.
    Az aksiyonlu oyuncu aynı takım + mevki ortalamasına büzülür."""

    def __init__(self, actions: Sequence[Action], appearances: Sequence[Appearance]) -> None:
        position = {(p.team_id, p.player_id): p.position for p in appearances}
        sums: dict[tuple[str, bool], Vec] = defaultdict(lambda: np.zeros(2))
        counts: dict[tuple[str, bool], int] = defaultdict(int)
        group_sums: dict[tuple[str, str | None, bool | None], Vec] = defaultdict(
            lambda: np.zeros(2)
        )
        group_counts: dict[tuple[str, str | None, bool | None], int] = defaultdict(int)
        for a in actions:
            if a.player_id is None:
                continue
            state = _in_possession(a)
            xy = np.array([a.start_x, a.start_y])
            pos = position.get((a.team_id, a.player_id))
            sums[(a.player_id, state)] += xy
            counts[(a.player_id, state)] += 1
            for key in ((a.team_id, pos, state), (a.team_id, pos, None)):
                group_sums[key] += xy
                group_counts[key] += 1
        self._cache: dict[tuple[str, bool], Vec] = {}
        for p in appearances:
            for state in (True, False):
                fallback = self._fallback(p, state, sums, counts, group_sums, group_counts)
                n = counts.get((p.player_id, state), 0)
                s = sums[(p.player_id, state)] if n else np.zeros(2)
                self._cache[(p.player_id, state)] = (s + SHRINK_K * fallback) / (n + SHRINK_K)

    @staticmethod
    def _fallback(
        p: Appearance,
        state: bool,
        sums: dict[tuple[str, bool], Vec],
        counts: dict[tuple[str, bool], int],
        group_sums: dict[tuple[str, str | None, bool | None], Vec],
        group_counts: dict[tuple[str, str | None, bool | None], int],
    ) -> Vec:
        """Büzülme hedefi: takım + mevki (aynı durum) → oyuncunun tüm aksiyonları → takım + mevki
        (tüm durumlar) → saha ortası."""
        key = (p.team_id, p.position, state)
        if group_counts.get(key):
            return group_sums[key] / group_counts[key]
        n = sum(counts.get((p.player_id, s), 0) for s in (True, False))
        if n:
            total = sum((sums[(p.player_id, s)] for s in (True, False)), np.zeros(2))
            return total / n
        key_all = (p.team_id, p.position, None)
        if group_counts.get(key_all):
            return group_sums[key_all] / group_counts[key_all]
        return np.array(_CENTRE)

    def mean(self, player_id: str, in_possession: bool) -> Vec:
        return self._cache[(player_id, in_possession)]


def _assign(
    rows: Vec,
    priors: Vec,
    anchor_residuals: list[Vec],
    shift: bool,
    track_xy: Vec | None = None,
    track_w: Vec | None = None,
) -> list[int | None]:
    """Satır → aday indeksi (Macar). `shift`: öteleme çapalardan başlar, eşleşmelerle
    güncellenir. `track_*`: beklenen konum = w · son konum + (1 − w) · (öncül + öteleme)."""
    if len(rows) == 0 or len(priors) == 0:
        return [None] * len(rows)
    offset = np.mean(anchor_residuals, axis=0) if anchor_residuals else np.zeros(2)
    iterations = SHIFT_ITERATIONS if shift else 1
    result: list[int | None] = [None] * len(rows)
    for _ in range(iterations):
        expected = priors + (offset if shift else 0.0)
        if track_xy is not None and track_w is not None:
            expected = track_w[:, None] * track_xy + (1 - track_w[:, None]) * expected
        cost = np.linalg.norm(rows[:, None, :] - expected[None, :, :], axis=2)
        r_idx, c_idx = linear_sum_assignment(cost)
        result = [None] * len(rows)
        for r, c in zip(r_idx, c_idx, strict=True):
            result[int(r)] = int(c)
        residuals = [rows[r] - priors[c] for r, c in zip(r_idx, c_idx, strict=True)]
        offset = np.mean(residuals + anchor_residuals, axis=0)
    return result


def _identify_frame(
    action: Action,
    rows: list[FreezeFramePlayer],
    on_pitch: dict[str, list[Appearance]],
    priors: _Priors,
    other_team: str,
    variant: IdentityVariant,
    *,
    infer: bool,
    anchor_actor: bool,
    tracks: _Tracks | None,
) -> list[str | None]:
    ids: list[str | None] = [None] * len(rows)
    own_xy: list[Vec | None] = [None] * len(rows)
    actor_on_ball = _in_possession(action)
    for teammate, team in ((True, action.team_id), (False, other_team)):
        in_possession = actor_on_ball if teammate else not actor_on_ball
        candidates = on_pitch.get(team, [])
        keepers = [p.player_id for p in candidates if p.position == _GOALKEEPER]
        taken: set[str] = set()
        anchor_residuals: list[Vec] = []
        free_rows: list[int] = []
        side = [i for i, f in enumerate(rows) if f.teammate == teammate]
        for i in side:
            f = rows[i]
            own_xy[i] = (
                np.array([f.x, f.y])
                if teammate
                else np.array([PITCH_LENGTH - f.x, PITCH_WIDTH - f.y])
            )
        # Aktör çapası önce (kaleci aktörken kaleci satırı ayrıca gelebilir). Sağlayıcı nadiren iki
        # satırı aktör işaretler: aksiyon başlangıcına en yakını çapa, diğerleri bilinmiyor.
        actor_id = action.player_id if anchor_actor else None
        actor_rows = [i for i in side if rows[i].actor] if actor_id is not None else []
        start = (action.start_x, action.start_y)
        anchor = min(
            actor_rows, key=lambda i: math.dist((rows[i].x, rows[i].y), start), default=None
        )
        if anchor is not None and actor_id is not None:
            ids[anchor] = actor_id
            taken.add(actor_id)
            anchor_xy = own_xy[anchor]
            if anchor_xy is not None and any(p.player_id == actor_id for p in candidates):
                anchor_residuals.append(anchor_xy - priors.mean(actor_id, in_possession))
        for i in side:
            if i in actor_rows:
                continue
            if rows[i].keeper:
                if len(keepers) == 1 and keepers[0] not in taken:
                    ids[i] = keepers[0]
                    taken.add(keepers[0])
            else:
                free_rows.append(i)
        if not infer or not free_rows or not (pool := _pool(candidates, taken)):
            continue
        points = np.array([own_xy[i] for i in free_rows])
        expected = np.array([priors.mean(pid, in_possession) for pid in pool])
        track_xy, track_w = (
            _track_terms(tracks, pool, action, expected) if tracks is not None else (None, None)
        )
        chosen = _assign(
            points,
            expected,
            anchor_residuals,
            variant is not IdentityVariant.PRIOR,
            track_xy,
            track_w,
        )
        for i, c in zip(free_rows, chosen, strict=True):
            ids[i] = pool[c] if c is not None else None
    if tracks is not None:
        for pid, pos in zip(ids, own_xy, strict=True):
            if pid is not None and pos is not None:
                tracks[pid] = (action.period_id, action.time_seconds, pos)
    return ids


def _pool(candidates: list[Appearance], taken: set[str]) -> list[str]:
    return [
        p.player_id for p in candidates if p.position != _GOALKEEPER and p.player_id not in taken
    ]


def _track_terms(
    tracks: _Tracks, pool: list[str], action: Action, fallback: Vec
) -> tuple[Vec, Vec]:
    """Aday başına son konum ve ağırlık; pencere dışı / farklı dönem → w = 0."""
    xy = fallback.copy()
    w = np.zeros(len(pool))
    for k, pid in enumerate(pool):
        seen = tracks.get(pid)
        if seen is None or seen[0] != action.period_id:
            continue
        dt = action.time_seconds - seen[1]
        if 0 <= dt <= TRACK_WINDOW_S:
            xy[k] = seen[2]
            w[k] = math.exp(-dt / TRACK_TAU_S)
    return xy, w


@enrichers.register(
    "frame_identity",
    requires={Capability.EVENTS, Capability.LINEUPS, Capability.FREEZE_FRAMES},
    version=VERSION,
)
def identify_frames(
    md: MatchData,
    variant: IdentityVariant = IdentityVariant.PRIOR_SHIFT,
    *,
    infer: bool = True,
    anchor_actor: bool = True,
) -> MatchData:
    """Kare satırlarına `player_id` yazar. `infer=False`: yalnız çapalar (aktör, kaleci).
    `anchor_actor=False`: aktör satırı da çıkarılır (doğrulama: aktör gizleme)."""
    if not md.freeze_frames:
        return md
    by_action = {a.action_id: a for a in md.actions}
    minutes = expanded_minutes(md.actions)
    priors = _Priors(md.actions, md.appearances)
    teams = (md.match.home_team_id, md.match.away_team_id)

    frames: dict[int, list[FreezeFramePlayer]] = defaultdict(list)
    for f in md.freeze_frames:
        frames[f.action_id].append(f)

    tracks: _Tracks | None = {} if variant is IdentityVariant.TRACK else None
    result: list[FreezeFramePlayer] = []
    for action_id, rows in sorted(frames.items()):
        action = by_action[action_id]
        minute = minutes[action_id]
        on_pitch: dict[str, list[Appearance]] = defaultdict(list)
        for p in md.appearances:
            if p.minute_in - LINEUP_TOLERANCE_MIN <= minute <= p.minute_out + LINEUP_TOLERANCE_MIN:
                on_pitch[p.team_id].append(p)
        other = teams[1] if action.team_id == teams[0] else teams[0]
        ids = _identify_frame(
            action,
            rows,
            on_pitch,
            priors,
            other,
            variant,
            infer=infer,
            anchor_actor=anchor_actor,
            tracks=tracks,
        )
        result.extend(
            f.model_copy(update={"player_id": pid}) for f, pid in zip(rows, ids, strict=True)
        )
    return md.model_copy(update={"freeze_frames": tuple(result)})
