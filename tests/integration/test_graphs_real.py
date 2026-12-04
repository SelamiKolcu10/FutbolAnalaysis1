"""Gerçek lig verisinde graf kurucular ve metrikler (Faz 1 çıkış koşulu)."""

from pathlib import Path

import pytest

from nf_core import ActionResult, MatchData
from nf_graph.builders import PASS_TYPES_PUBLIC, build
from nf_graph.metrics import compute
from nf_storage.canonical import CanonicalParquetStore

CANONICAL = Path("data/canonical")

pytestmark = [
    pytest.mark.real_data,
    pytest.mark.skipif(
        not (CANONICAL / "public" / "matches").exists(), reason="kanonik veri yüklenmemiş"
    ),
]


@pytest.fixture(scope="module")
def league() -> list[MatchData]:
    store = CanonicalParquetStore(CANONICAL, tenant_id="public")
    return store.read_all_match_data("wyscout:364")


def _teams(league: list[MatchData]) -> list[str]:
    return sorted({md.match.home_team_id for md in league})


def test_twenty_team_pass_networks(league: list[MatchData]) -> None:
    teams = _teams(league)
    assert len(teams) == 20
    for team in teams:
        matches = [md for md in league if team in (md.match.home_team_id, md.match.away_team_id)]
        g = build("pass_network", matches, team_id=team)
        assert len(g.nodes) >= 11, team
        successful = sum(
            1
            for md in matches
            for a in md.actions
            if a.team_id == team
            and a.action_type in PASS_TYPES_PUBLIC
            and a.result is ActionResult.SUCCESS
        )
        # her başarılı pasın alıcısı bulunamayabilir ama kenar toplamı onu aşamaz
        assert 0.8 * successful <= g.total_weight() <= successful, team
        pr = compute("pagerank", g)
        assert sum(pr.values()) == pytest.approx(1.0)


def test_pressing_networks_exist(league: list[MatchData]) -> None:
    for team in _teams(league):
        matches = [md for md in league if team in (md.match.home_team_id, md.match.away_team_id)]
        g = build("defensive_chain", matches, team_id=team)
        # Wyscout SPADL ikili mücadeleleri çoğunlukla düşürüyor → zincirler seyrek (bkz. Faz 1b)
        assert g.total_weight() >= 20, team


def test_league_player_zone_graph(league: list[MatchData]) -> None:
    g = build("player_zone", league, team_id=None)
    players = [n for n in g.nodes if n.kind == "player"]
    zones = [n for n in g.nodes if n.kind == "zone"]
    assert len(players) > 400 and len(zones) == 24
