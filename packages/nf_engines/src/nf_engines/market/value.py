"""Piyasa değeri yardımcıları: kesmeden önceki son değer, kadro değerleri ve bütçe bandı.

Bütçe bandı yalnızca kesmeden önceki bilgiyle kurulur (gelen oyuncunun kimliği kullanılmaz):
- `none`: bant yok;
- `squad_max`: tavan = hedef takımın düzenli oyuncularının en yüksek değeri ("kulüp en değerli
  oyuncusundan pahalısını almaz");
- `slot_band`: boşluk oyuncusunun değerinin 1/`SLOT_BAND_FACTOR` ile `SLOT_BAND_FACTOR` katı arası.
Dayanak bilinmiyorsa bant o yönde açık kalır. Değeri bilinmeyen aday banttan geçer.
"""

import math
from collections.abc import Mapping, Sequence
from datetime import date
from enum import StrEnum

from nf_core import CanonicalModel, MarketValue, MatchData
from nf_engines.common import PlayerSummary, team_matches

SLOT_BAND_FACTOR = 3.0  # Faz 5f: deneyden önce sabitlendi


class ValueRule(StrEnum):
    NONE = "none"
    SQUAD_MAX = "squad_max"
    SLOT_BAND = "slot_band"


class ValueBand(CanonicalModel):
    rule: ValueRule
    min_eur: float | None = None
    max_eur: float | None = None

    def admits(self, value: float | None) -> bool:
        if value is None:
            return True
        if self.min_eur is not None and value < self.min_eur:
            return False
        return self.max_eur is None or value <= self.max_eur


def latest_values(values: Sequence[MarketValue], as_of: date | None) -> dict[str, float]:
    """Oyuncu başına kesmeden (`as_of`, hariç) önceki son değer; `as_of` None ise en son değer."""
    latest: dict[str, MarketValue] = {}
    for v in values:
        if as_of is not None and v.date >= as_of:
            continue
        if v.player_id not in latest or v.date > latest[v.player_id].date:
            latest[v.player_id] = v
    return {pid: v.value_eur for pid, v in latest.items()}


def squad_values(
    matches: Sequence[MatchData], team_id: str, values: Mapping[str, float], *, min_minutes: float
) -> list[float]:
    """Takımda ≥ `min_minutes` oynamış, değeri bilinen oyuncuların değerleri."""
    own = PlayerSummary(team_matches(matches, team_id), team_id=team_id)
    return [values[p] for p in own.eligible(min_minutes) if p in values]


def value_band(
    rule: ValueRule | str, *, squad_values: Sequence[float], slot_value: float | None
) -> ValueBand:
    rule = ValueRule(rule)
    if rule is ValueRule.SQUAD_MAX and squad_values:
        return ValueBand(rule=rule, max_eur=max(squad_values))
    if rule is ValueRule.SLOT_BAND and slot_value:
        return ValueBand(
            rule=rule, min_eur=slot_value / SLOT_BAND_FACTOR, max_eur=slot_value * SLOT_BAND_FACTOR
        )
    return ValueBand(rule=rule)


def value_distance(value: float | None, anchor: float | None) -> float | None:
    """|ln(değer / dayanak)|; biri bilinmiyor ya da sıfırsa None."""
    if not value or not anchor or value <= 0 or anchor <= 0:
        return None
    return abs(math.log(value / anchor))
