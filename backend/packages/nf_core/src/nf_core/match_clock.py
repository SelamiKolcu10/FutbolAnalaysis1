"""Maç saati: aksiyon → önceki dönemlerin oynanan süresini içeren maç dakikası.

Adaptörlerin kadro (`Appearance.minute_in/out`) kuralıyla aynı: dönem uzunluğu son aksiyondan,
eksik ara dönem normal süreyle (45/45/15/15) sayılır; penaltı dönemi (5) eklenmez.
"""

from collections.abc import Iterable

from nf_core.models.action import Action

_REGULAR_PERIOD_MINUTES = (45.0, 45.0, 15.0, 15.0)


def expanded_minutes(actions: Iterable[Action]) -> dict[int, float]:
    """Aksiyon kimliği → genişletilmiş maç dakikası."""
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
