"""Geriye dönük test düzeneği: "bugün" sayılan tarihe göre geçmiş/gelecek ayrımı ve gerçek
olaylar (teknik direktörün yokluktaki gerçek yedeği).

Kesme kuralı: başlama saati kesmeden önce olan maç geçmiştir; saati bilinmeyen maç sızıntı
olmadığı kanıtlanamadığı için geçmişe girmez. Depodaki karşılığı:
`CanonicalParquetStore.read_all_match_data(before=...)`.
"""

from collections.abc import Sequence
from datetime import datetime

from nf_core import CanonicalModel, MatchData
from nf_engines.common import team_matches
from nf_engines.irreplaceability import Status, appearance_of, availability, chronological


def history(matches: Sequence[MatchData], as_of: datetime) -> list[MatchData]:
    return [md for md in matches if md.match.kickoff is not None and md.match.kickoff < as_of]


def future(matches: Sequence[MatchData], as_of: datetime) -> list[MatchData]:
    return [md for md in matches if md.match.kickoff is not None and md.match.kickoff >= as_of]


class ReplacementEvent(CanonicalModel):
    team_id: str
    player_id: str  # yok olan düzenli oyuncu
    match_id: str
    kickoff: datetime | None
    replacement_id: str  # teknik direktörün yerine ilk 11'e koyduğu oyuncu
    previous_starters: tuple[str, ...]  # oyuncunun son ilk 11'de olduğu maçın ilk 11'i


def _starters(md: MatchData, team_id: str) -> dict[str, str | None]:
    return {
        a.player_id: a.position for a in md.appearances if a.team_id == team_id and a.is_starter
    }


def replacement_events(
    matches: Sequence[MatchData], team_id: str, player_id: str, *, present_min_minutes: int
) -> tuple[list[ReplacementEvent], int]:
    """Oyuncunun yok olduğu maçlardaki gerçek yedek ve belirsiz kalan olay sayısı.

    Yokluk maçının ilk 11'i, oyuncunun ilk 11'de olduğu bir önceki maçın ilk 11'iyle
    karşılaştırılır. Tek yeni oyuncu varsa o; birden çoksa oyuncuyla aynı mevkideki tek yeni
    oyuncu; değilse (veya önceki maç yoksa) olay belirsizdir.
    """
    own = chronological(team_matches(matches, team_id))
    status = availability(own, team_id, player_id, present_min_minutes=present_min_minutes)
    events: list[ReplacementEvent] = []
    ambiguous = 0
    last_start: MatchData | None = None
    for md in own:
        mid = md.match.match_id
        app = appearance_of(md, team_id, player_id)
        if status.get(mid) is Status.ABSENT:
            chosen = None
            before: dict[str, str | None] = {}
            if last_start is not None:
                before = _starters(last_start, team_id)
                now = _starters(md, team_id)
                new = sorted(set(now) - set(before) - {player_id})
                position = before.get(player_id)
                same = [p for p in new if now[p] == position]
                if len(new) == 1:
                    chosen = new[0]
                elif len(same) == 1:
                    chosen = same[0]
            if chosen is None:
                ambiguous += 1
            else:
                events.append(
                    ReplacementEvent(
                        team_id=team_id,
                        player_id=player_id,
                        match_id=mid,
                        kickoff=md.match.kickoff,
                        replacement_id=chosen,
                        previous_starters=tuple(sorted(before)),
                    )
                )
        if app is not None and app.is_starter:
            last_start = md
    return events, ambiguous
