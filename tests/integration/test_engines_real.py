"""Gerçek lig verisinde motorlar ve kendi kendini bulma (Faz 2 çıkış koşulu)."""

from pathlib import Path

import pytest

from nf_core import MatchData
from nf_engines import PhaseGroup
from nf_engines.role import RoleRequest, role_profiles
from nf_engines.similarity import SimilarityRequest, similar_players
from nf_storage.canonical import CanonicalParquetStore
from nf_validation.self_retrieval import compare, self_retrieval

CANONICAL = Path("data/canonical")

pytestmark = [
    pytest.mark.real_data,
    pytest.mark.skipif(
        not (CANONICAL / "public" / "matches").exists(), reason="kanonik veri yüklenmemiş"
    ),
]


@pytest.fixture(scope="module")
def league() -> list[MatchData]:
    return CanonicalParquetStore(CANONICAL, tenant_id="public").read_all_match_data("wyscout:364")


def test_role_profiles_every_team(league: list[MatchData]) -> None:
    teams = sorted({md.match.home_team_id for md in league})
    for team in teams:
        result = role_profiles(
            league,
            RoleRequest(team_id=team, phase_group=PhaseGroup.IN_POSSESSION, min_minutes=900),
        )
        assert len(result.profiles) >= 11, team
        for p in result.profiles:
            share = sum(p.zone_share)
            assert share == pytest.approx(1.0) or share == 0.0
        assert max(p.pagerank for p in result.profiles) > 0


def test_similarity_ranks_league(league: list[MatchData]) -> None:
    query = next(a.player_id for md in league for a in md.appearances if a.position == "MD")
    result = similar_players(league, SimilarityRequest(query_player_id=query, min_minutes=0))
    scores = [r.score for r in result.ranking]
    assert scores == sorted(scores, reverse=True)
    assert query not in {r.player_id for r in result.ranking}


def test_self_retrieval_exit_criterion(league: list[MatchData]) -> None:
    scores = self_retrieval(
        league, ["simrank", "stats_vector", "netmf"], list(PhaseGroup), min_minutes=900
    )
    simrank_in = next(
        s for s in scores if s.method == "simrank" and s.phase_group is PhaseGroup.IN_POSSESSION
    )
    assert simrank_in.queries > 100
    assert simrank_in.mrr > 0.4  # regresyon koruması (Faz 2: 0.509)
    comparisons = compare(scores, "simrank", ["stats_vector", "netmf"])
    assert all(c.verdict != "worse" for c in comparisons), comparisons
