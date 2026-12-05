"""Öneri orkestrasyonu: test_fit ligi — t'den giden hub d için en iyi aday s'deki c olmalı."""

from datetime import date
from typing import Any

import pytest

from nf_core import MarketValue, MatchData, Player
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


def test_age_filter_applies_before_shortlist(league: list[MatchData]) -> None:
    ctx = MarketContext(players=(Player(player_id="c", name="Cem", birth_date=date(1980, 1, 1)),))
    r = recommend(league, _request(as_of=date(2018, 1, 1), max_age=30.0), context=ctx)
    assert "c" not in {x.player_id for x in r.candidates}
    assert r.filtered_out == 1 and all(x.passes_filters for x in r.candidates)


def _values(**eur: float) -> tuple[MarketValue, ...]:
    return tuple(
        MarketValue(player_id=p, date=date(2017, 7, 1), value_eur=v) for p, v in eur.items()
    )


def test_value_rules_filter_pool_by_budget(league: list[MatchData]) -> None:
    ctx = MarketContext(values=_values(a=2e6, d=1e7, b=2e7, c=1e8, c2=5e6))
    kw: dict[str, Any] = {"as_of": date(2018, 1, 1), "top_n": 40}

    def ids(**extra: Any) -> set[str]:
        return {
            x.player_id for x in recommend(league, _request(**kw, **extra), context=ctx).candidates
        }

    assert ids(value_rule="none") == {"c", "c2", "o1", "o2"}
    # varsayılan squad_max (Faz 5f): t'nin en değerli düzenli oyuncusu b (20 M€) → c (100 M€)
    # elenir; değeri bilinmeyen o1/o2 kalır
    assert ids() == ids(value_rule="squad_max") == {"c2", "o1", "o2"}
    # boşluk d 10 M€ → bant 3.3–30 M€: c2 (5) içinde, c (100) dışında
    r = recommend(league, _request(value_rule="slot_band", **kw), context=ctx)
    assert {x.player_id for x in r.candidates} == {"c2", "o1", "o2"}
    assert r.value_band is not None and r.value_band.max_eur == pytest.approx(3e7)
    assert r.filtered_out == 1
    # açık sınır kuralın o yönünü ezer
    assert ids(value_rule="slot_band", min_value_eur=6e6) == {"o1", "o2"}


def test_fine_position_drops_wide_players_from_pool(league: list[MatchData]) -> None:
    coarse = {c.player_id for c in recommend(league, _request()).candidates}
    fine = {c.player_id for c in recommend(league, _request(position_level="fine")).candidates}
    assert "c2" in coarse  # MD ama kenarda (y = 60)
    assert fine == {"c"}  # yalnızca merkez orta saha (d gibi)
