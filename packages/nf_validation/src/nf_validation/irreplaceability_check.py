"""Simülasyon ve gerçek: vazgeçilmezlik simülasyonu, gerçek yokluk maçlarındaki ağ değişimini
tahmin ediyor mu? Oyuncular üzerinde Spearman korelasyonu, bootstrap %95 aralığı ve p değeri."""

from collections.abc import Sequence

import numpy as np
from scipy.stats import spearmanr

from nf_core import CanonicalModel
from nf_engines.irreplaceability import IrreplaceabilityResult


class CorrelationReport(CanonicalModel):
    metric: str
    n: int
    spearman: float
    ci_low: float
    ci_high: float
    p_value: float


def _rho(x: np.ndarray, y: np.ndarray) -> float:  # type: ignore[type-arg]
    if np.ptp(x) == 0 or np.ptp(y) == 0:
        return 0.0
    return float(spearmanr(x, y).statistic)


def correlate(
    results: Sequence[IrreplaceabilityResult], metric: str, *, n_boot: int = 2000, seed: int = 0
) -> CorrelationReport:
    pairs = [
        (p.simulated[metric], p.observed.effect[metric])
        for r in results
        for p in r.players
        if p.observed is not None and metric in p.observed.effect
    ]
    n = len(pairs)
    if n < 3:
        return CorrelationReport(metric=metric, n=n, spearman=0.0, ci_low=0.0, ci_high=0.0,
                                 p_value=1.0)  # fmt: skip
    x = np.array([s for s, _ in pairs])
    y = np.array([o for _, o in pairs])
    rho = _rho(x, y)
    p_value = float(spearmanr(x, y).pvalue) if rho != 0.0 else 1.0
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boots = np.array([_rho(x[i], y[i]) for i in idx])
    low, high = (float(v) for v in np.quantile(boots, [0.025, 0.975]))
    return CorrelationReport(
        metric=metric, n=n, spearman=rho, ci_low=low, ci_high=high, p_value=p_value
    )


def correlation_table(reports: Sequence[CorrelationReport]) -> str:
    head = "| Metrik | Oyuncu | Spearman | %95 aralık | p |"
    sep = "| --- | ---: | ---: | --- | ---: |"
    rows = [
        f"| {r.metric} | {r.n} | {r.spearman:+.3f} | [{r.ci_low:+.3f}, {r.ci_high:+.3f}] | "
        f"{r.p_value:.3g} |"
        for r in reports
    ]
    return "\n".join([head, sep, *rows])
