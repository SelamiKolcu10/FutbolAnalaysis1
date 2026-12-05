"""Öneri orkestrasyonu: test_fit ligi — t'den giden hub d için en iyi aday s'deki c olmalı."""

from datetime import date
from typing import Any

import pytest

from nf_core import MatchData, Player
from nf_engines.market import MarketContext
from nf_engines.recommendation import RecommendationRequest, recommend
from nf_engines.similarity import SimilarityRequest, similar_players

SPOTS = {
    "a": (20.0, 30.0),
    "s1": (21.0, 31.0),
    "u1": (22.0, 30.0),
    "d": (50.0, 30.0),
    "c": (51.0, 31.0),
    "e": (49.0, 30.0),
    "c2": (100.0, 60.0),
    "b": (85.0, 30.0),
    "s2": (86.0, 31.0),
    "u2": (86.0, 30.0),
    "o1": (50.0, 60.0),
    "o2": (60.0, 60.0),
}
OPP = [("o1", 0, 90, "MD"), ("o2", 0, 90, "MD")]


@pytest.fixture
def league(lineup_match: Any) -> list[MatchData]:
    teams = {
        "t": (
            [("a", 0, 90, "DF"), ("d", 0, 90, "MD"), ("b", 0, 90, "FW")],
            [["a", "d", "b", "d", "a"]] * 4,
        ),
        "s": (
            [("s1", 0, 90, "DF"), ("c", 0, 90, "MD"), ("s2", 0, 90, "FW")],
            [["s1", "c", "s2", "c", "s1"]] * 4,
        ),
        "u": (
            [("u1", 0, 90, "DF"), ("c2", 0, 90, "MD"), ("u2", 0, 90, "FW")],
            [["u1", "u2", "u1"]] * 4 + [["u1", "c2"]],
        ),
    }
    ms = []
    for i in range(2):
        for k, (team, (lineup, chains)) in enumerate(teams.items()):
            ms.append(
                lineup_match(
                    f"{team}{i}",
                    10 * k + i,
                    team,
                    "o",
                    {team: lineup, "o": OPP},
                    {team: chains, "o": [["o1", "o2"]]},
                    spots=SPOTS,
                )
            )
    return ms


def _request(**kw: Any) -> RecommendationRequest:
    return RecommendationRequest(
        target_team_id="t", departing_player_id="d", min_minutes=0, mapping_min_minutes=90, **kw
    )


def test_like_for_like_candidate_ranked_first_with_explanation(league: list[MatchData]) -> None:
    ctx = MarketContext(players=(Player(player_id="c", name="Cem"),))
    r = recommend(league, _request(), context=ctx)
    assert r.candidates[0].player_id == "c"
    assert [c.rank for c in r.candidates] == list(range(1, len(r.candidates) + 1))
    ids = {c.player_id for c in r.candidates}
    assert "d" not in ids and "e" not in ids and ids <= {"c", "c2", "o1", "o2"}  # aynı mevki (MD)
    top = r.candidates[0]
    assert "Cem" in top.explanation and "onarıyor" in top.explanation
    assert 0.0 <= top.score <= 1.0
    assert r.provenance.algorithm == "recommendation"


def test_precomputed_similarity_and_weights(league: list[MatchData]) -> None:
    sim = similar_players(league, SimilarityRequest(query_player_id="d", min_minutes=0, top_n=1000))
    only_fit = recommend(
        league, _request(weights={"similarity": 0, "fit": 1, "market": 0}), similarity=sim
    )
    assert only_fit.candidates[0].player_id == "c"
    with pytest.raises(ValueError, match="ağırlık"):
        _request(weights={"similarity": 1.0, "nope": 1.0})


def test_filters_push_failing_candidates_down(league: list[MatchData]) -> None:
    ctx = MarketContext(players=(Player(player_id="c", name="Cem", birth_date=date(1980, 1, 1)),))
    r = recommend(league, _request(as_of=date(2018, 1, 1), max_age=30.0), context=ctx)
    assert r.candidates[-1].player_id == "c" and not r.candidates[-1].passes_filters


def test_fine_position_drops_wide_players_from_pool(league: list[MatchData]) -> None:
    coarse = {c.player_id for c in recommend(league, _request()).candidates}
    fine = {c.player_id for c in recommend(league, _request(position_level="fine")).candidates}
    assert "c2" in coarse  # MD ama kenarda (y = 60)
    assert fine == {"c"}  # yalnızca merkez orta saha (d gibi)
