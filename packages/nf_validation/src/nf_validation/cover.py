"""CoverNetwork doğrulaması (Faz 6f, önceden konan kural): örtme oranı oyuncuya özgü mü?

Maçlar tarihe göre sıralanır; tek ve çift sıradaki maçlar iki yarıdır. Her yarıda ≥ 15 çıkışı
olan oyuncularda `cover_rate` yarı-yarı Spearman ρ. Oyuncu ≥ 8 ve ρ ≥ 0,30 → kararlı; ρ < 0,30 →
keşif; oyuncu < 8 → sonuçsuz. docs/plans/2026-12-06-faz6f-cover-network.md
"""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from scipy.stats import spearmanr

from nf_core import PITCH_LENGTH
from nf_graph.builders.cover_network import Engagement

MIN_PER_HALF = 15
MIN_PLAYERS = 8
RHO_THRESHOLD = 0.30


class Verdict(StrEnum):
    STABLE = "stable"
    EXPLORATORY = "exploratory"
    INCONCLUSIVE = "inconclusive"


@dataclass(frozen=True)
class CoverReliability:
    players: int
    rho: float | None
    verdict: Verdict
    rates: dict[str, tuple[float, float]] = field(default_factory=dict)  # oyuncu → (tek, çift)


def _rate(es: Sequence[Engagement]) -> float:
    return sum(e.covered for e in es) / len(es)


def split_half_reliability(
    engagements_by_match: Mapping[str, Sequence[Engagement]],
    match_order: Sequence[str],
    *,
    min_per_half: int = MIN_PER_HALF,
    min_players: int = MIN_PLAYERS,
    threshold: float = RHO_THRESHOLD,
) -> CoverReliability:
    """`match_order`: tarihe göre sıralı maç kimlikleri."""
    halves: list[dict[str, list[Engagement]]] = [defaultdict(list), defaultdict(list)]
    for i, match_id in enumerate(match_order):
        for e in engagements_by_match.get(match_id, ()):
            halves[i % 2][e.player_id].append(e)
    players = sorted(
        p
        for p in halves[0]
        if len(halves[0][p]) >= min_per_half and len(halves[1].get(p, ())) >= min_per_half
    )
    rates = {p: (_rate(halves[0][p]), _rate(halves[1][p])) for p in players}
    rho: float | None = None
    if len(players) >= 3:
        value = float(spearmanr([rates[p][0] for p in players], [rates[p][1] for p in players])[0])
        rho = None if value != value else value  # NaN (sabit oranlar) → None
    if len(players) < min_players or rho is None:
        verdict = Verdict.INCONCLUSIVE
    else:
        verdict = Verdict.STABLE if rho >= threshold else Verdict.EXPLORATORY
    return CoverReliability(len(players), rho, verdict, rates)


def describe(engagements: Sequence[Engagement]) -> dict[str, Any]:
    """Genel örtme oranı ve çıkış konumunun üçte birine göre (takımın çerçevesinde)."""
    thirds: dict[str, list[Engagement]] = {"defensive": [], "middle": [], "attacking": []}
    for e in engagements:
        key = ("defensive", "middle", "attacking")[min(int(e.x / (PITCH_LENGTH / 3)), 2)]
        thirds[key].append(e)
    return {
        "engagements": len(engagements),
        "cover_rate": _rate(engagements) if engagements else None,
        "by_third": {
            k: {"n": len(v), "cover_rate": _rate(v) if v else None} for k, v in thirds.items()
        },
    }
