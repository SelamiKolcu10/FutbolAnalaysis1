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
    "z": (20.0, 60.0),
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
            lineup.append(("z", 60, 90, "DF"))  # z daha çok dakika alır, başka bölgede
            chain = ["y", "a", "h", "b", "h", "e", "b", "z", "a"]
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
        methods=["simrank", "stats_vector", "minutes", "position_minutes", "position_simrank"],
        min_share=0.5,
        min_minutes=0,
        ks=(1, 3),
    )
    by = {s.method: s for s in scores}
    assert by["simrank"].events == 1
    assert by["simrank"].ranks == {"h@m6": 1}
    assert by["stats_vector"].hit_at[1] == 1.0
    assert by["position_minutes"].ranks == {"h@m6": 1}
    assert by["position_simrank"].ranks == {"h@m6": 1}
    # havuz = önceki ilk 11 (a, h, b, y) dışı: e ve z; dakika tabanında z (6 × 30) önde
    assert by["minutes"].ranks == {"h@m6": 2}
    assert by["minutes"].mrr == pytest.approx(0.5)
    assert by["simrank"].mean_pool == pytest.approx(2.0)
    assert by["simrank"].random_hit_at[1] == pytest.approx(0.5)


def test_no_events_gives_empty_scores(season: list[MatchData]) -> None:
    scores = manager_replacement(
        season[:6], team_ids=["t1"], methods=["minutes"], min_share=0.5, min_minutes=0
    )
    assert scores[0].events == 0 and scores[0].mrr == 0.0


def _departed_season(make: Any) -> list[MatchData]:
    """h m7'de yok (m8'de döner), e (MD, m2–m6 arası 10'ar dk) başlar. d (MD) yalnızca m0'da
    89 dk oynayıp kayboluyor: dakika kuralında e'nin önünde, son 5 maç filtresinde havuz dışı."""
    ms = []
    for i in range(9):
        xi = [("a", 0, 90, "DF"), ("b", 0, 90, "FW"), ("y", 0, 90, "DF")]
        xi.append(("e", 0, 90, "MD") if i == 7 else ("h", 0, 90, "MD"))
        if i == 0:
            xi.append(("d", 1, 90, "MD"))
        elif 2 <= i <= 6:
            xi.append(("e", 80, 90, "MD"))
        chains = {"t1": [[p for p, *_ in xi]], "t2": [["q", "r"]]}
        ms.append(make(f"m{i}", i, "t1", "t2", {"t1": xi, "t2": OPP}, chains))
    return ms


def test_recent_filter_drops_departed_player_from_pool(lineup_match: Any) -> None:
    scores = manager_replacement(
        _departed_season(lineup_match),
        team_ids=["t1"],
        methods=["position_minutes", "recent5_position_minutes", "recent10_position_minutes"],
        min_share=0.5,
        min_minutes=0,
        ks=(1,),
    )
    by = {s.method: s.ranks for s in scores}
    assert by["position_minutes"] == {"h@m7": 2}  # d (89 dk) e'nin (50 dk) önünde
    assert by["recent5_position_minutes"] == {"h@m7": 1}  # d son 5 maçta yok
    assert by["recent10_position_minutes"] == {"h@m7": 2}  # pencere tüm geçmiş
