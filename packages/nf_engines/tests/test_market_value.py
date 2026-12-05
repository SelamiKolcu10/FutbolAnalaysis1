"""Piyasa değeri yardımcıları: kesmeden önceki son değer, kadro değerleri, bütçe bandı."""

import math
from datetime import date
from typing import Any

import pytest

from nf_core import MarketValue, MatchData
from nf_engines.market import (
    SLOT_BAND_FACTOR,
    ValueBand,
    ValueRule,
    latest_values,
    squad_values,
    value_band,
    value_distance,
)


def _v(pid: str, day: date, eur: float) -> MarketValue:
    return MarketValue(player_id=pid, date=day, value_eur=eur)


def test_latest_values_respect_cutoff() -> None:
    values = [
        _v("a", date(2017, 6, 1), 1e6),
        _v("a", date(2017, 12, 1), 2e6),
        _v("a", date(2018, 2, 1), 9e6),  # kesmeden sonra: görülmez
        _v("b", date(2018, 3, 1), 5e6),  # yalnızca kesmeden sonra değeri var
    ]
    assert latest_values(values, date(2018, 1, 1)) == {"a": 2e6}
    assert latest_values(values, None) == {"a": 9e6, "b": 5e6}


def test_squad_values_only_regulars_of_team(lineup_match: Any) -> None:
    lineups = {
        "t": [("t1", 0, 90, "MD"), ("t2", 0, 30, "MD")],
        "o": [("o1", 0, 90, "MD")],
    }
    chains = {"t": [["t1", "t2"]], "o": [["o1"]]}
    ms: list[MatchData] = [lineup_match(f"m{i}", i, "t", "o", lineups, chains) for i in range(2)]
    known = {"t1": 4e6, "t2": 9e7, "o1": 1e8}
    # t2 yalnızca 60 dk oynadı (< 90); o1 başka takımda
    assert squad_values(ms, "t", known, min_minutes=90) == [4e6]
    assert sorted(squad_values(ms, "t", known, min_minutes=0)) == [4e6, 9e7]
    assert squad_values(ms, "t", {}, min_minutes=0) == []


def test_value_band_rules() -> None:
    squad = [1e6, 2e7, 5e6]
    assert value_band(ValueRule.NONE, squad_values=squad, slot_value=1e7) == ValueBand(
        rule=ValueRule.NONE
    )
    top = value_band(ValueRule.SQUAD_MAX, squad_values=squad, slot_value=None)
    assert (top.min_eur, top.max_eur) == (None, 2e7)
    band = value_band("slot_band", squad_values=squad, slot_value=9e6)
    assert band.min_eur == pytest.approx(9e6 / SLOT_BAND_FACTOR)
    assert band.max_eur == pytest.approx(9e6 * SLOT_BAND_FACTOR)
    # dayanak bilinmiyorsa bant açık kalır
    assert value_band(ValueRule.SQUAD_MAX, squad_values=[], slot_value=1e7).max_eur is None
    assert value_band(ValueRule.SLOT_BAND, squad_values=squad, slot_value=None).min_eur is None


def test_band_admits_unknown_and_inside_values() -> None:
    band = ValueBand(rule=ValueRule.SLOT_BAND, min_eur=1e6, max_eur=1e7)
    assert band.admits(None)  # bilinmeyen değer geçer
    assert band.admits(1e6) and band.admits(1e7) and band.admits(5e6)
    assert not band.admits(9e5) and not band.admits(2e7)
    assert ValueBand(rule=ValueRule.NONE).admits(1e9)


def test_value_distance_is_symmetric_log_ratio() -> None:
    assert value_distance(3e6, 1e6) == pytest.approx(math.log(3))
    assert value_distance(1e6, 3e6) == pytest.approx(math.log(3))
    assert value_distance(None, 1e6) is None
    assert value_distance(1e6, None) is None
    assert value_distance(0.0, 1e6) is None
