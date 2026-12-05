"""Teknik direktör yedeği: h yokken onun bölgesinde oynayan e oynar; y daha çok dakika almış
ama farklı bölgede bir savunmacı. Benzerlik e'yi ilk sıraya koymalı, dakika tabanı koymamalı."""

from typing import Any

import pytest

from nf_core import MatchData
from nf_validation.manager_replacement import manager_replacement

SPOTS = {
    "a": (20.0, 34.0),
    "h": (44.0, 30.0),  # e ile aynı 17,5 × 17 bölgede
    "e": (46.0, 31.0),
    "b": (85.0, 34.0),
    "y": (25.0, 5.0),
    "q": (50.0, 34.0),
    "r": (60.0, 34.0),
}
OPP = [("q", 0, 90, "MD"), ("r", 0, 90, "MD")]


def _season(make: Any) -> list[MatchData]:
    ms = []
    for i in range(8):
        if i == 6:  # h yok, e başlar
            lineup = [
                ("a", 0, 90, "DF"),
                ("e", 0, 90, "MD"),
                ("b", 0, 90, "FW"),
                ("y", 0, 90, "DF"),
            ]
            chain = ["y", "a", "e", "b"]
        else:
            lineup = [
                ("a", 0, 90, "DF"),
                ("h", 0, 90, "MD"),
                ("b", 0, 90, "FW"),
                ("y", 0, 90, "DF"),
            ]
            lineup.append(("e", 70, 90, "MD"))  # e yedekten girer, h'nin bölgesinde oynar
            chain = ["y", "a", "h", "b", "h", "e", "b"]
        chains = {"t1": [chain] * 4, "t2": [["q", "r"]] * 2}
        ms.append(make(f"m{i}", i, "t1", "t2", {"t1": lineup, "t2": OPP}, chains, spots=SPOTS))
    return ms


@pytest.fixture
def season(lineup_match: Any) -> list[MatchData]:
    return _season(lineup_match)


def test_similarity_ranks_true_replacement_first(season: list[MatchData]) -> None:
    scores = manager_replacement(
        season,
        team_ids=["t1"],
        methods=["simrank", "stats_vector", "minutes", "position_minutes"],
        min_share=0.5,
        min_minutes=0,
        ks=(1, 3),
    )
    by = {s.method: s for s in scores}
    assert by["simrank"].events == 1
    assert by["simrank"].ranks == {"h@m6": 1}
    assert by["stats_vector"].hit_at[1] == 1.0
    assert by["position_minutes"].ranks == {"h@m6": 1}
    # dakika tabanı: a, b, y (her biri 6 × 90) e'nin (6 × 20) önünde
    assert by["minutes"].ranks == {"h@m6": 4}
    assert by["minutes"].mrr == pytest.approx(0.25)
    assert by["simrank"].mean_pool == pytest.approx(4.0)  # a, b, y, e
    assert by["simrank"].random_hit_at[1] == pytest.approx(0.25)


def test_no_events_gives_empty_scores(season: list[MatchData]) -> None:
    scores = manager_replacement(
        season[:6], team_ids=["t1"], methods=["minutes"], min_share=0.5, min_minutes=0
    )
    assert scores[0].events == 0 and scores[0].mrr == 0.0
