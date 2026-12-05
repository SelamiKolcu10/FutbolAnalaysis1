"""Pazar katmanı: gözlenen transferler, stil ve transfer yakınlığı, yaş/değer filtreleri."""

from datetime import date
from typing import Any

import pytest

from nf_core import MarketValue, MatchData, Player, Transfer
from nf_engines.market import MarketContext, MarketRequest, market, observed_transfers

SPOTS = {
    "x1": (10.0, 10.0),
    "x2": (20.0, 10.0),
    "y1": (11.0, 11.0),
    "y2": (21.0, 12.0),
    "z1": (90.0, 60.0),
    "z2": (95.0, 60.0),
    "m": (15.0, 10.0),
}


def _m(make: Any, mid: str, day: int, home: str, away: str, extra: dict[str, str]) -> MatchData:
    def lineup(t: str) -> list[tuple[str, int, int, str]]:
        base = [(f"{t}1", 0, 90, "MD"), (f"{t}2", 0, 90, "MD")]
        return base + ([("m", 0, 90, "MD")] if extra.get(t) else [])

    def chain(t: str) -> list[list[str]]:
        return [[f"{t}1", f"{t}2"] + (["m"] if extra.get(t) else [])] * 3

    return make(
        mid,
        day,
        home,
        away,
        {home: lineup(home), away: lineup(away)},
        {home: chain(home), away: chain(away)},
        spots=SPOTS,
    )


@pytest.fixture
def league(lineup_match: Any) -> list[MatchData]:
    """m önce x'te (gün 0–1), sonra z'de (gün 5) oynar: gözlenen transfer x → z."""
    return [
        _m(lineup_match, "g0", 0, "x", "z", {"x": "m"}),
        _m(lineup_match, "g1", 1, "y", "x", {"x": "m"}),
        _m(lineup_match, "g2", 2, "y", "z", {}),
        _m(lineup_match, "g5", 5, "z", "y", {"z": "m"}),
    ]


def test_observed_transfers_from_team_changes(league: list[MatchData]) -> None:
    assert observed_transfers(league) == [
        Transfer(
            player_id="m",
            from_team_id="x",
            to_team_id="z",
            date=date(2017, 8, 6),
            source="observed",
        )
    ]


def test_style_and_transfer_proximity_rank_candidates(league: list[MatchData]) -> None:
    ctx = MarketContext(
        players=(
            Player(player_id="x1", name="X1", birth_date=date(1990, 1, 1)),
            Player(player_id="z1", name="Z1", birth_date=date(1985, 1, 1)),
        ),
        values=(
            MarketValue(player_id="x1", date=date(2017, 7, 1), value_eur=2e7),
            MarketValue(player_id="x1", date=date(2018, 3, 1), value_eur=9e7),
        ),
        transfers=(
            Transfer(
                player_id="q",
                from_team_id="y",
                to_team_id="x",
                date=date(2016, 7, 1),
                source="transfermarkt",
            ),
        ),
    )
    result = market(
        league[:3],
        MarketRequest(
            target_team_id="y",
            candidate_player_ids=("x1", "z1"),
            as_of=date(2018, 1, 1),
            max_age=31.0,
            max_value_eur=5e7,
        ),
        context=ctx,
    )
    by = {c.player_id: c for c in result.candidates}
    assert by["x1"].team_id == "x" and by["z1"].team_id == "z"
    assert by["x1"].style_similarity > by["z1"].style_similarity
    assert by["x1"].transfer_proximity == pytest.approx(0.5)  # y – x doğrudan bağlı (1 adım)
    assert by["z1"].transfer_proximity == 0.0
    assert by["x1"].proximity > by["z1"].proximity
    assert by["x1"].market_value_eur == 2e7  # kesmeden önceki son değer
    assert by["x1"].age == pytest.approx(28.0, abs=0.01)
    assert by["x1"].passes_filters
    assert not by["z1"].passes_filters  # yaş 33 > 31
    assert any("yaş" in r for r in by["z1"].reasons)


def test_value_floor_and_unknown_value(league: list[MatchData]) -> None:
    ctx = MarketContext(values=(MarketValue(player_id="x1", date=date(2017, 7, 1), value_eur=2e6),))
    result = market(
        league[:3],
        MarketRequest(
            target_team_id="y",
            candidate_player_ids=("x1", "z1"),
            as_of=date(2018, 1, 1),
            min_value_eur=5e6,
        ),
        context=ctx,
    )
    by = {c.player_id: c for c in result.candidates}
    assert not by["x1"].passes_filters and any("alt sınır" in r for r in by["x1"].reasons)
    assert by["z1"].passes_filters  # değeri bilinmiyor → geçer, gerekçeye yazılır
    assert any("bilinmiyor" in r for r in by["z1"].reasons)


def test_unknown_candidate_rejected(league: list[MatchData]) -> None:
    with pytest.raises(ValueError, match="aday"):
        market(league, MarketRequest(target_team_id="y", candidate_player_ids=("nope",)))
