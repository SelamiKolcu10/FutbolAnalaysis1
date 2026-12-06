"""İnce mevki: kaba mevki + yanal konum (ortalama |y − 34|)."""

import pytest

from nf_core import MatchData
from nf_engines.common import WIDE_THRESHOLD_M, PlayerSummary, PositionLevel


def test_fine_position_splits_wide_from_central(role_league: list[MatchData]) -> None:
    s = PlayerSummary(role_league)
    assert s.position["a_lb"] == "MD"
    assert s.fine_position["a_lb"] == "MD-W"  # y = 5 / 8 → kenar
    assert s.fine_position["a_cm"] == "MD-C"
    assert s.fine_position["a_cb"] == "MD-C"
    assert s.fine_position["a_st"] == "FW-C"


def test_goalkeeper_and_unknown_stay_coarse(toy_match: MatchData) -> None:
    s = PlayerSummary([toy_match])
    assert s.fine_position["p4"] == "GK"  # kaleci bölünmez
    assert s.fine_position["q1"] is None  # mevkisi bilinmeyen
    assert s.fine_position["p1"] == "MD-C"  # ortalama |y−34| = 9.5


def test_positions_by_level(role_league: list[MatchData]) -> None:
    s = PlayerSummary(role_league)
    assert s.positions(PositionLevel.COARSE) is s.position
    assert s.positions(PositionLevel.FINE) is s.fine_position
    assert s.positions("fine") is s.fine_position


def test_thresholds_cover_outfield_positions_only() -> None:
    assert set(WIDE_THRESHOLD_M) == {"DF", "MD", "FW"}
    assert all(10.0 < v < 25.0 for v in WIDE_THRESHOLD_M.values())


def test_team_scope_uses_only_that_teams_actions(role_league: list[MatchData]) -> None:
    s = PlayerSummary(role_league, team_id="ta")
    assert set(s.fine_position) == {"a_cb", "a_lb", "a_cm", "a_st"}


def test_invalid_level_rejected(role_league: list[MatchData]) -> None:
    with pytest.raises(ValueError):
        PlayerSummary(role_league).positions("exact")
