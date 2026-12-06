"""Olası yedek: önce aynı mevki, sonra dakika; son ilk 11 ve (saha oyuncusunda) son maçlarda
oynamayanlar havuz dışı; kaleciye yalnızca kaleci. Gözlenen yedek: yokluk maçında ilk 11'e giren.

Sezon (t1, 8 maç): ilk 11 g1 (GK), a (DF), h (MD), b (FW). d (MD) ilk üç maçta 60'ar dk oynayıp
kayboluyor (ayrıldı); e (MD) m3'ten sonra 10'ar dk, m5'te h yokken ilk 11; f (FW) her maç 20 dk;
g2 (GK) m6'da 5 dk.
"""

from typing import Any

import pytest

from nf_core import MatchData
from nf_engines import engines
from nf_engines.common import PlayerSummary
from nf_engines.replacement import (
    ReplacementRequest,
    recent_players,
    replacement,
    rule_scores,
)

OPP = [("q", 0, 90, "MD"), ("r", 0, 90, "MD")]


def _lineup(i: int) -> list[tuple[str, int, int, str]]:
    xi = [("g1", 0, 85 if i == 6 else 90, "GK"), ("a", 0, 90, "DF"), ("b", 0, 90, "FW")]
    xi.append(("e", 0, 90, "MD") if i == 5 else ("h", 0, 90, "MD"))
    subs = [("f", 70, 90, "FW")]
    if i < 3:
        subs.append(("d", 30, 90, "MD"))
    elif i != 5:
        subs.append(("e", 80, 90, "MD"))
    if i == 6:
        subs.append(("g2", 85, 90, "GK"))
    return xi + subs


@pytest.fixture
def season(lineup_match: Any) -> list[MatchData]:
    return [
        lineup_match(
            f"m{i}",
            i,
            "t1",
            "t2",
            {"t1": _lineup(i), "t2": OPP},
            {"t1": [[p for p, *_ in _lineup(i)]], "t2": [["q", "r"]]},
        )
        for i in range(8)
    ]


def _request(**kw: Any) -> ReplacementRequest:
    return ReplacementRequest(team_id="t1", min_minutes=300.0, **kw)


def test_rule_prefers_same_position_then_minutes(season: list[MatchData]) -> None:
    summary = PlayerSummary(season, team_id="t1")
    scores = rule_scores(summary, "h", ["d", "e", "f"])
    assert sorted(scores, key=lambda p: -scores[p]) == ["d", "e", "f"]  # d 180 > e 130 dk, f FW


def test_recent_filter_marks_players_missing_from_last_matches(season: list[MatchData]) -> None:
    recent = recent_players(season, "t1", last=3)
    assert "d" not in recent and {"e", "f", "g2"} <= recent
    summary = PlayerSummary(season, team_id="t1")
    scores = rule_scores(summary, "h", ["d", "e", "f"], recent=recent)
    assert scores["d"] == float("-inf")
    assert scores["e"] > scores["f"] > scores["d"]


def test_engine_lists_likely_and_observed_replacements(season: list[MatchData]) -> None:
    result = replacement(season, _request(recent_matches=3))
    by_player = {p.player_id: p for p in result.players}
    assert sorted(by_player) == ["a", "b", "g1", "h"]  # düzenli oyuncular

    h = by_player["h"]
    assert h.position == "MD"
    assert [c.player_id for c in h.likely] == ["e", "f"]  # d ayrıldı; g2 kaleci
    assert h.likely[0].position == "MD" and h.likely[0].minutes == pytest.approx(130.0)
    assert [(o.player_id, o.matches) for o in h.observed] == [("e", 1)]
    assert h.ambiguous == 0

    assert [c.player_id for c in by_player["b"].likely] == ["f", "e"]
    assert [c.player_id for c in by_player["g1"].likely] == ["g2"]  # kaleciye yalnızca kaleci
    assert by_player["a"].observed == ()


def test_without_recent_filter_departed_player_stays(season: list[MatchData]) -> None:
    result = replacement(season, _request(recent_matches=None))
    h = next(p for p in result.players if p.player_id == "h")
    assert [c.player_id for c in h.likely] == ["d", "e", "f"]


def test_k_limits_list_and_engine_is_registered(season: list[MatchData]) -> None:
    result = replacement(season, _request(recent_matches=None, k=1))
    assert all(len(p.likely) <= 1 for p in result.players)
    assert result.provenance.algorithm == "replacement"
    assert engines.get("replacement") is not None
