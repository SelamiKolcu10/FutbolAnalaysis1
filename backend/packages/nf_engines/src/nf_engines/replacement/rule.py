"""Olası yedek kuralı: önce aynı mevki, sonra sezon dakikası (Faz 3'te hocanın gerçek yedeğini
en iyi bilen taban, `position_minutes`). Motor ve doğrulama aynı fonksiyonu kullanır."""

from collections.abc import Collection, Iterable, Sequence

from nf_core import MatchData
from nf_engines.common import PlayerSummary, team_matches
from nf_engines.irreplaceability import chronological

GOALKEEPER = "GK"
SAME_POSITION_BONUS = 1e6  # dakikadan büyük: aynı mevki her zaman önce


def recent_players(matches: Sequence[MatchData], team_id: str, *, last: int) -> set[str]:
    """Takımın kronolojik son `last` maçında sahaya çıkan oyuncular."""
    own = chronological(team_matches(matches, team_id))
    window = own[-last:] if last > 0 else []
    return {
        a.player_id
        for md in window
        for a in md.appearances
        if a.team_id == team_id and a.minutes_played > 0
    }


def rule_scores(
    summary: PlayerSummary,
    player_id: str,
    pool: Iterable[str],
    *,
    recent: Collection[str] | None = None,
) -> dict[str, float]:
    """Aday → skor (büyük önce). `recent` verilirse içinde olmayan aday −∞ (son maçlarda yok:
    ayrılmış ya da uzun süredir oynamıyor)."""
    position = summary.position.get(player_id)
    scores = {}
    for c in pool:
        if recent is not None and c not in recent:
            scores[c] = float("-inf")
            continue
        bonus = SAME_POSITION_BONUS if summary.position.get(c) == position else 0.0
        scores[c] = bonus + summary.minutes.get(c, 0.0)
    return scores
