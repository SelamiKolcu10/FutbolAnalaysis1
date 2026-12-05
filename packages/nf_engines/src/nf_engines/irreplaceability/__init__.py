"""Vazgeçilmezlik motoru: simüle (ağdan çıkarma) ve gözlenen (gerçek yokluk) etki."""

from nf_engines.irreplaceability.availability import (
    Status,
    appearance_of,
    availability,
    chronological,
    regulars,
)
from nf_engines.irreplaceability.engine import (
    TEAM_METRICS,
    IrreplaceabilityRequest,
    IrreplaceabilityResult,
    ObservedImpact,
    PlayerImpact,
    irreplaceability,
    opponent_strength,
)

__all__ = [
    "TEAM_METRICS",
    "IrreplaceabilityRequest",
    "IrreplaceabilityResult",
    "ObservedImpact",
    "PlayerImpact",
    "Status",
    "appearance_of",
    "availability",
    "chronological",
    "irreplaceability",
    "opponent_strength",
    "regulars",
]
