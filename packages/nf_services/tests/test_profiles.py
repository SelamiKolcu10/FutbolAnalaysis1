"""ProfileService: sonuç deposundaki rol profillerini tipli olarak sunar."""

from pathlib import Path
from typing import Any

import pytest

from nf_engines import PhaseGroup
from nf_services import ProfileService, RoleProfileOut
from nf_storage.results import ResultParquetStore


def _row(player: str, team: str, group: str, **kw: Any) -> dict[str, Any]:
    return {
        "player_id": player,
        "team_id": team,
        "phase_group": group,
        "position": "MD",
        "minutes": 900.0,
        "actions_per90": 50.0,
        "zone_share": [0.5, 0.5],
        "pagerank": 0.1,
        "hub": 0.1,
        "authority": 0.1,
        "betweenness": 0.0,
        "clustering": 0.2,
        "top_links": [{"player_id": "x", "weight": 3.0}],
        "triangles": [],
        "press_out_per90": 1.0,
        "press_in_per90": 1.0,
        "xt_per90": 0.1,
        "xt_net_per90": 0.05,
        "player_name": player.upper(),
        "data_version": "matches:1:abc",
        "algorithm_version": "1.0.0",
        "provenance_key": "k",
    } | kw


@pytest.fixture
def service(tmp_path: Path) -> ProfileService:
    store = ResultParquetStore(tmp_path, tenant_id="public")
    store.write(
        "role_profiles",
        [
            _row("p1", "t1", "in_possession", pagerank=0.3),
            _row("p2", "t1", "in_possession", pagerank=0.5),
            _row("p1", "t1", "out_of_possession"),
            _row("q1", "t2", "in_possession"),
        ],
    )
    return ProfileService(store)


def test_team_profiles_sorted_by_pagerank(service: ProfileService) -> None:
    out = service.team_profiles("t1", PhaseGroup.IN_POSSESSION)
    assert [p.player_id for p in out] == ["p2", "p1"]
    assert isinstance(out[0], RoleProfileOut) and out[0].player_name == "P2"
    assert out[0].top_links[0].weight == 3.0
    assert len(service.team_profiles("t1")) == 3  # faz grubu verilmezse hepsi


def test_player_profiles_and_missing(service: ProfileService) -> None:
    groups = [p.phase_group for p in service.player_profiles("p1")]
    assert groups == [PhaseGroup.IN_POSSESSION, PhaseGroup.OUT_OF_POSSESSION]
    assert service.player_profiles("yok") == []
