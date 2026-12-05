"""Maç verisinden gözlenen transferler: oyuncunun art arda iki maçı farklı takımlardaysa transfer
(kiralık dahil). Tarih = yeni takımdaki ilk maçın günü. Transfermarkt verisi yokken pazar
katmanının transfer ağını besler."""

from collections.abc import Sequence

from nf_core import MatchData, Transfer
from nf_engines.irreplaceability import chronological


def observed_transfers(matches: Sequence[MatchData]) -> list[Transfer]:
    last_team: dict[str, str] = {}
    result = []
    for md in chronological(matches):
        for a in sorted(md.appearances, key=lambda a: a.player_id):
            if a.minutes_played <= 0:
                continue
            prev = last_team.get(a.player_id)
            if prev is not None and prev != a.team_id and md.match.kickoff is not None:
                result.append(
                    Transfer(
                        player_id=a.player_id,
                        from_team_id=prev,
                        to_team_id=a.team_id,
                        date=md.match.kickoff.date(),
                        source="observed",
                    )
                )
            last_team[a.player_id] = a.team_id
    return result
