"""Replacement motoru: "Yerine kim oynar?" — kurala göre olası yedek ve gözlenen gerçek yedek.

- Olası yedek: aday havuzu takımda oynamış, oyuncunun son ilk 11'inde olmayan oyuncular (o 11
  zaten sahada); kaleciye yalnızca kaleci, saha oyuncusuna yalnızca saha oyuncusu. Saha
  oyuncusu adayı ayrıca takımın son `recent_matches` maçında oynamış olmalı. Sıra
  `rule_scores`: önce aynı mevki, sonra sezon dakikası. Kaleciye güncellik uygulanmaz (yedek
  kaleci nadiren oynar).
- Gözlenen yedek: oyuncunun yok olduğu maçlarda ilk 11'e giren (`replacement_events`), maç
  sayısıyla; belirlenemeyen yokluklar ayrıca sayılır.

Düzenli oyuncu tanımı vazgeçilmezlik motoruyla aynıdır; iki sonuç oyuncu bazında birleşir.
"""

from collections import Counter
from collections.abc import Sequence

from pydantic import Field

from nf_core import CanonicalModel, Capability, MatchData, Provenance
from nf_engines.common import PlayerSummary, data_version_of, engines, team_matches
from nf_engines.irreplaceability import chronological, regulars
from nf_engines.replacement.events import replacement_events, starters
from nf_engines.replacement.rule import GOALKEEPER, recent_players, rule_scores

VERSION = "1.0.0"
NAME = "replacement"


class ReplacementRequest(CanonicalModel):
    team_id: str
    k: int = Field(default=3, ge=1)
    # None: güncellik filtresi yok. 5: Faz 5e backtest'inde üç ligde de 10'dan ve filtresizden iyi
    recent_matches: int | None = Field(default=5, ge=1)
    min_share: float = Field(default=0.5, ge=0, le=1)
    min_minutes: float = Field(default=900.0, ge=0)
    present_min_minutes: int = Field(default=60, ge=0)


class Candidate(CanonicalModel):
    player_id: str
    position: str | None
    minutes: float  # takımdaki sezon dakikası


class ObservedReplacement(CanonicalModel):
    player_id: str
    matches: int  # oyuncu yokken ilk 11'e girdiği maç sayısı


class PlayerReplacement(CanonicalModel):
    player_id: str
    position: str | None
    likely: tuple[Candidate, ...]  # kural sırası
    observed: tuple[ObservedReplacement, ...]  # çok maçtan aza
    ambiguous: int  # yedeği belirlenemeyen yokluk maçı


class ReplacementResult(CanonicalModel):
    team_id: str
    players: tuple[PlayerReplacement, ...]
    provenance: Provenance


def _last_starting_xi(own: Sequence[MatchData], team_id: str, player_id: str) -> set[str]:
    for md in reversed(chronological(own)):
        xi = starters(md, team_id)
        if player_id in xi:
            return set(xi)
    return set()


@engines.register(NAME, requires={Capability.LINEUPS}, version=VERSION)
def replacement(matches: Sequence[MatchData], request: ReplacementRequest) -> ReplacementResult:
    team = request.team_id
    own = team_matches(matches, team)
    summary = PlayerSummary(own, team_id=team)
    recent = (
        recent_players(own, team, last=request.recent_matches)
        if request.recent_matches is not None
        else None
    )

    players = []
    for pid in regulars(own, team, min_share=request.min_share, min_minutes=request.min_minutes):
        keeper = summary.position.get(pid) == GOALKEEPER
        taken = {pid} | _last_starting_xi(own, team, pid)
        pool = [
            c
            for c, m in summary.minutes.items()
            if m > 0 and c not in taken and (summary.position.get(c) == GOALKEEPER) == keeper
        ]
        scores = rule_scores(summary, pid, pool, recent=None if keeper else recent)
        ranked = sorted(
            (c for c in pool if scores[c] > float("-inf")), key=lambda c: (-scores[c], c)
        )
        likely = tuple(
            Candidate(player_id=c, position=summary.position.get(c), minutes=summary.minutes[c])
            for c in ranked[: request.k]
        )
        events, ambiguous = replacement_events(
            own, team, pid, present_min_minutes=request.present_min_minutes
        )
        counts = Counter(e.replacement_id for e in events)
        observed = tuple(
            ObservedReplacement(player_id=c, matches=n)
            for c, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        )
        players.append(
            PlayerReplacement(
                player_id=pid,
                position=summary.position.get(pid),
                likely=likely,
                observed=observed,
                ambiguous=ambiguous,
            )
        )

    return ReplacementResult(
        team_id=team,
        players=tuple(players),
        provenance=Provenance(
            data_version=data_version_of(own),
            algorithm=NAME,
            algorithm_version=VERSION,
            params=request.model_dump(mode="json"),
        ),
    )
