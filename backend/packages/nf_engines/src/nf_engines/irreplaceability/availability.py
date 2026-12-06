"""Oyuncu müsaitliği: düzenli oyuncular ve maç başına var/yok durumu.

Sakatlık/ceza verisi olmadığından "yok" = oyuncunun takımdaki ilk ve son maçı arasında olup
o maçta hiç oynamaması (rotasyon dahil). "Var" = ilk 11 ve ≥ `present_min_minutes` dakika.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from enum import StrEnum

from nf_core import Appearance, MatchData
from nf_engines.common import team_matches

_EPOCH = datetime.min.replace(tzinfo=UTC)


class Status(StrEnum):
    PRESENT = "present"
    ABSENT = "absent"
    PARTIAL = "partial"  # yedekten girdi veya erken çıktı: iki gruba da girmez


def chronological(matches: Sequence[MatchData]) -> list[MatchData]:
    return sorted(matches, key=lambda md: (md.match.kickoff or _EPOCH, md.match.match_id))


def appearance_of(md: MatchData, team_id: str, player_id: str) -> Appearance | None:
    return next(
        (a for a in md.appearances if a.team_id == team_id and a.player_id == player_id), None
    )


def regulars(
    matches: Sequence[MatchData], team_id: str, *, min_share: float, min_minutes: float
) -> list[str]:
    """Takımın maçlarının ≥ `min_share` kadarında oynamış ve ≥ `min_minutes` dakikası olanlar."""
    own = team_matches(matches, team_id)
    played: dict[str, int] = {}
    minutes: dict[str, float] = {}
    for md in own:
        for a in md.appearances:
            if a.team_id == team_id and a.minutes_played > 0:
                played[a.player_id] = played.get(a.player_id, 0) + 1
                minutes[a.player_id] = minutes.get(a.player_id, 0.0) + a.minutes_played
    return sorted(
        p for p, n in played.items() if n >= min_share * len(own) and minutes[p] >= min_minutes
    )


def availability(
    matches: Sequence[MatchData], team_id: str, player_id: str, *, present_min_minutes: int
) -> dict[str, Status]:
    """Maç kimliği → durum; yalnızca oyuncunun takımdaki ilk ve son maçı arasındaki maçlar."""
    own = chronological(team_matches(matches, team_id))
    apps = [appearance_of(md, team_id, player_id) for md in own]
    played = [i for i, a in enumerate(apps) if a is not None and a.minutes_played > 0]
    if not played:
        return {}
    result: dict[str, Status] = {}
    for md, a in zip(
        own[played[0] : played[-1] + 1], apps[played[0] : played[-1] + 1], strict=True
    ):
        if a is None or a.minutes_played == 0:
            status = Status.ABSENT
        elif a.is_starter and a.minutes_played >= present_min_minutes:
            status = Status.PRESENT
        else:
            status = Status.PARTIAL
        result[md.match.match_id] = status
    return result
