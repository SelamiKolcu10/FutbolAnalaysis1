"""Sinerji etkinliği (Faz 7e, önceden konan kural): ikili birlikte sahadayken takımın standart xT'si
(90 dk başına) yalnız biri sahadayken ölçülene göre — skoru yüksek ikililerde fark büyük mü?

Birlikte = ikisi de sahada; ayrı = yalnız biri sahada (kadro dakikaları). Aksiyon dakikası
`nf_core.expanded_minutes` (kadro kuralıyla aynı). xT yalnız başarılı hareketlerden. Oyun durumu
kontrol edilmez. docs/plans/2026-12-06-faz7e-sinerji-etkinligi.md
"""

import bisect
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from scipy.stats import spearmanr

from nf_core import ActionResult, MatchData, expanded_minutes

MIN_APART_MINUTES = 270.0


@dataclass(frozen=True)
class PairEffect:
    team_id: str
    players: tuple[str, str]
    score: float  # sinerji skoru (takım içi yüzdelik)
    together_minutes: float
    apart_minutes: float
    together_xt90: float
    apart_xt90: float

    @property
    def effect(self) -> float:
        return self.together_xt90 - self.apart_xt90


class _MatchTimeline:
    def __init__(self, md: MatchData, team: str) -> None:
        minutes = expanded_minutes(md.actions)
        pairs = sorted(
            (minutes[a.action_id], a.xt or 0.0)
            for a in md.actions
            if a.team_id == team and a.xt is not None and a.result is ActionResult.SUCCESS
        )
        self.times = [m for m, _ in pairs]
        self.prefix = [0.0]
        for _, x in pairs:
            self.prefix.append(self.prefix[-1] + x)
        self.spans = {
            p.player_id: (float(p.minute_in), float(p.minute_out))
            for p in md.appearances
            if p.team_id == team
        }

    def xt_between(self, start: float, end: float) -> float:
        """[start, end) aralığındaki takım xT'si."""
        if end <= start:
            return 0.0
        lo = bisect.bisect_left(self.times, start)
        hi = bisect.bisect_left(self.times, end)
        return self.prefix[hi] - self.prefix[lo]


class TeamTimeline:
    """Takımın maçları: oyuncu sahada aralıkları ve xT önek toplamları (ikili sorguları hızlı)."""

    def __init__(self, matches: Sequence[MatchData], team: str) -> None:
        self.team = team
        self.matches = [
            _MatchTimeline(md, team)
            for md in matches
            if team in (md.match.home_team_id, md.match.away_team_id)
        ]


def pair_effect(timeline: TeamTimeline, players: tuple[str, str], score: float) -> PairEffect:
    a, b = players
    together_m = apart_m = together_x = apart_x = 0.0
    for m in timeline.matches:
        sa, sb = m.spans.get(a), m.spans.get(b)
        if sa is None and sb is None:
            continue
        overlap = (max(sa[0], sb[0]), min(sa[1], sb[1])) if sa and sb else (0.0, 0.0)
        ov_min = max(overlap[1] - overlap[0], 0.0)
        ov_xt = m.xt_between(*overlap) if ov_min > 0 else 0.0
        total_min = sum(s[1] - s[0] for s in (sa, sb) if s)
        total_xt = sum(m.xt_between(*s) for s in (sa, sb) if s)
        together_m += ov_min
        together_x += ov_xt
        apart_m += total_min - 2 * ov_min
        apart_x += total_xt - 2 * ov_xt
    return PairEffect(
        team_id=timeline.team,
        players=players,
        score=score,
        together_minutes=together_m,
        apart_minutes=apart_m,
        together_xt90=together_x * 90 / together_m if together_m else 0.0,
        apart_xt90=apart_x * 90 / apart_m if apart_m else 0.0,
    )


def rank_correlation(
    pairs: Sequence[tuple[float, float]], *, n_boot: int = 2000, seed: int = 0
) -> tuple[float, float, float]:
    """(Spearman ρ, %95 bootstrap alt, üst)."""
    x = np.array([p for p, _ in pairs], dtype=float)
    y = np.array([q for _, q in pairs], dtype=float)

    def rho(i: np.ndarray) -> float:  # type: ignore[type-arg]
        xi, yi = x[i], y[i]
        if np.ptp(xi) == 0 or np.ptp(yi) == 0:
            return 0.0
        return float(spearmanr(xi, yi).statistic)

    n = len(x)
    if n < 3:
        return 0.0, 0.0, 0.0
    point = rho(np.arange(n))
    idx = np.random.default_rng(seed).integers(0, n, size=(n_boot, n))
    boots = np.array([rho(i) for i in idx])
    low, high = (float(v) for v in np.quantile(boots, [0.025, 0.975]))
    return point, low, high
