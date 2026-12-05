"""Ligler arası benzerlik: komşu listelerinde sorguyla aynı mevki payı ve önceden konan kural."""

import pytest

from nf_validation.cross_league import (
    PositionAgreement,
    cross_league_verdicts,
    position_agreement,
)

POSITIONS = {
    "q1": "MD-C",
    "q2": "FW-W",
    "a": "MD-C",
    "b": "FW-W",
    "c": "MD-C",
    "d": "DF-C",
    "e": "MD-C",
    "x": None,
}
LEAGUE_OF = {"q1": "en", "q2": "en", "a": "en", "b": "en", "c": "de", "d": "de", "e": "de"}


def _row(query: str, league: str, neighbours: list[str], phase: str = "in_possession") -> dict:
    return {
        "player_id": query,
        "competition_id": league,
        "phase_group": phase,
        "ranking": [{"rank": i, "player_id": n} for i, n in enumerate(neighbours, start=1)],
    }


def test_league_pool_share_and_baseline_from_same_league_candidates() -> None:
    [got] = position_agreement([_row("q1", "en", ["a", "b"])], POSITIONS, LEAGUE_OF, "league")
    assert got.pool == "league" and got.phase_group == "in_possession" and got.queries == 1
    assert got.share == pytest.approx(0.5)  # a aynı, b farklı
    # taban: en'deki diğer adaylar (q2, a, b) içinde MD-C payı
    assert got.baseline == pytest.approx(1 / 3)


def test_other_pool_uses_candidates_outside_excluded_league_and_top() -> None:
    rows = [_row("q1", "en", ["c", "d", "e"])]
    [got] = position_agreement(rows, POSITIONS, LEAGUE_OF, "other_leagues", top=2)
    assert got.share == pytest.approx(0.5)  # ilk 2: c aynı, d farklı
    assert got.baseline == pytest.approx(2 / 3)  # de: c, d, e


def test_queries_without_position_or_neighbours_are_skipped_and_phases_averaged() -> None:
    rows = [
        _row("q1", "en", ["a"]),
        _row("q2", "en", ["a"]),
        _row("x", "en", ["a"]),  # mevkii bilinmiyor
        _row("q1", "en", []),  # sıralama boş
        _row("q1", "en", ["b"], phase="set_piece"),
    ]
    got = position_agreement(rows, POSITIONS, LEAGUE_OF, "league")
    assert [(g.phase_group, g.queries, g.share) for g in got] == [
        ("in_possession", 2, 0.5),
        ("set_piece", 1, 0.0),
    ]


def _agreement(pool: str, phase: str, share: float) -> PositionAgreement:
    return PositionAgreement(pool=pool, phase_group=phase, queries=10, share=share, baseline=0.2)


def test_verdict_passes_within_tolerance_and_fails_beyond() -> None:
    agreements = [
        _agreement("league", "in_possession", 0.60),
        _agreement("other_leagues", "in_possession", 0.56),
        _agreement("league", "out_of_possession", 0.60),
        _agreement("other_leagues", "out_of_possession", 0.54),
    ]
    got = cross_league_verdicts(agreements, tolerance=0.05)
    assert [(v.phase_group, round(v.difference, 2), v.passed) for v in got] == [
        ("in_possession", -0.04, True),
        ("out_of_possession", -0.06, False),
    ]
