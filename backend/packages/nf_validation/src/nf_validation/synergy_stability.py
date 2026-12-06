"""Sinerji kalıcılık sınaması (Faz 7d, önceden konan kural).

İkili oranının (hücum: paslaşma, savunma: pres zinciri; ortak 90 dk başına) sezonun iki yarısında
(tek/çift maçlar) yarı-yarı Spearman ρ'su. Mevki karıştırıcısı (stoper–stoper doğal olarak çok
paslaşır) için asıl ölçü **mevki çifti artığı**: her yarıda aynı kaba mevki çiftinin ortalaması
çıkarılır. Kural: artık ρ ≥ 0,30 ve %95 bootstrap alt sınırı > 0 → ikiliye özgü kalıcı.
docs/plans/2026-12-06-faz7d-tam-sinerji.md
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

import numpy as np
from scipy.stats import spearmanr

RHO_THRESHOLD = 0.30


class Verdict(StrEnum):
    PAIR_SPECIFIC = "pair_specific"
    NOT_PAIR_SPECIFIC = "not_pair_specific"
    INCONCLUSIVE = "inconclusive"


@dataclass(frozen=True)
class PairRate:
    team_id: str
    players: tuple[str, str]
    positions: str  # sıralı kaba mevki çifti, ör. "DF-MD"
    half_a: float
    half_b: float


@dataclass(frozen=True)
class Stability:
    n: int
    raw_rho: float
    residual_rho: float
    ci_low: float
    ci_high: float
    verdict: Verdict


def residualize(pairs: Sequence[PairRate]) -> list[tuple[float, float]]:
    """Her yarıda aynı mevki çiftinin ortalaması çıkarılmış oranlar (girdi sırasıyla)."""
    groups: dict[str, list[PairRate]] = defaultdict(list)
    for p in pairs:
        groups[p.positions].append(p)
    mean = {
        k: (float(np.mean([p.half_a for p in v])), float(np.mean([p.half_b for p in v])))
        for k, v in groups.items()
    }
    return [(p.half_a - mean[p.positions][0], p.half_b - mean[p.positions][1]) for p in pairs]


def _rho(x: np.ndarray, y: np.ndarray) -> float:  # type: ignore[type-arg]
    if np.ptp(x) == 0 or np.ptp(y) == 0:
        return 0.0
    return float(spearmanr(x, y).statistic)


def stability(
    pairs: Sequence[PairRate],
    *,
    n_boot: int = 2000,
    seed: int = 0,
    threshold: float = RHO_THRESHOLD,
) -> Stability:
    n = len(pairs)
    if n < 10:
        return Stability(n, 0.0, 0.0, 0.0, 0.0, Verdict.INCONCLUSIVE)
    raw = _rho(np.array([p.half_a for p in pairs]), np.array([p.half_b for p in pairs]))
    res = residualize(pairs)
    x = np.array([a for a, _ in res])
    y = np.array([b for _, b in res])
    rho = _rho(x, y)
    idx = np.random.default_rng(seed).integers(0, n, size=(n_boot, n))
    boots = np.array([_rho(x[i], y[i]) for i in idx])
    low, high = (float(v) for v in np.quantile(boots, [0.025, 0.975]))
    verdict = Verdict.PAIR_SPECIFIC if rho >= threshold and low > 0 else Verdict.NOT_PAIR_SPECIFIC
    return Stability(n, raw, rho, low, high, verdict)
