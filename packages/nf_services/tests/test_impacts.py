"""ImpactService: `impacts` satırlarından takımın "giderse ne olur" görünümü (tipli)."""

from pathlib import Path
from typing import Any

from nf_engines import PhaseGroup
from nf_services import ImpactService, TeamImpactOut
from nf_storage.results import ResultParquetStore

BASELINE = {"pass_volume": 400.0, "global_efficiency": 0.5}


def _row(player: str, team: str, observed: dict[str, Any] | None) -> dict[str, Any]:
    return {
        "team_id": team,
        "phase_group": "in_possession",
        "player_id": player,
        "player_name": player.upper(),
        "player_short_name": None,
        "simulated": {"pass_volume": 0.1, "global_efficiency": 0.02},
        "observed": observed,
        "baseline": BASELINE,
        "data_version": "dv",
        "algorithm_version": "1.0.0",
        "provenance_key": "k",
    }


def test_team_impact_round_trips_nested_rows(tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    observed = {
        "n_absent": 4,
        "n_present": 20,
        "effect": {"pass_volume": 0.1, "global_efficiency": 0.0},
    }
    store.write(
        "impacts",
        [_row("b", "t1", None), _row("a", "t1", observed), _row("z", "t2", None)],
    )
    impact = ImpactService(store).team_impact("t1")
    assert isinstance(impact, TeamImpactOut)
    assert impact.phase_group is PhaseGroup.IN_POSSESSION
    # metrik sırası motorun TEAM_METRICS sırası
    assert impact.metrics == ["pass_volume", "global_efficiency"]
    assert impact.baseline == BASELINE
    assert [p.player_id for p in impact.players] == ["a", "b"]  # ada göre
    assert impact.players[0].observed is not None
    assert impact.players[0].observed.n_absent == 4
    assert impact.players[1].observed is None
    assert impact.data_version == "dv" and impact.algorithm_version == "1.0.0"
    assert impact.network == "pass_network"  # eski satırlarda alan yok → pas ağı


def test_team_impact_none_when_missing(tmp_path: Path) -> None:
    service = ImpactService(ResultParquetStore(tmp_path, tenant_id="club_a"))
    assert service.team_impact("t1") is None


def _replacement(player: str, team: str) -> dict[str, Any]:
    return {
        "team_id": team,
        "player_id": player,
        "position": "MD",
        "likely": [
            {
                "player_id": "e",
                "player_name": "Eli Ek",
                "player_short_name": "E. Ek",
                "position": "MD",
                "minutes": 130.0,
            }
        ],
        "observed": [],
        "ambiguous": 2,
        "data_version": "dv",
        "algorithm_version": "1.0.0",
        "provenance_key": "k",
    }


def test_team_impact_attaches_replacements_by_player(tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    store.write("impacts", [_row("a", "t1", None), _row("b", "t1", None)])
    store.write("replacements", [_replacement("a", "t1"), _replacement("a", "t2")])
    impact = ImpactService(store).team_impact("t1")
    assert impact is not None
    a, b = impact.players
    assert a.replacement is not None
    assert [c.player_name for c in a.replacement.likely] == ["Eli Ek"]
    assert a.replacement.likely[0].minutes == 130.0
    assert a.replacement.observed == [] and a.replacement.ambiguous == 2
    assert b.replacement is None  # yedek satırı yok
    assert impact.replacement_algorithm_version == "1.0.0"


def test_team_impact_without_replacements_collection(tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    store.write("impacts", [_row("a", "t1", None)])
    impact = ImpactService(store).team_impact("t1")
    assert impact is not None
    assert impact.players[0].replacement is None
    assert impact.replacement_algorithm_version is None


def test_defensive_rows_served_by_phase_group_with_network(tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    defensive = _row("a", "t1", None) | {
        "phase_group": "out_of_possession",
        "network": "defensive_chain",
        "simulated": {"pass_volume": 0.3},
        "baseline": {"pass_volume": 50.0},
    }
    attack_row = _row("a", "t1", None) | {"network": "pass_network"}
    store.write("impacts", [attack_row, defensive])
    attack = ImpactService(store).team_impact("t1")
    defence = ImpactService(store).team_impact("t1", PhaseGroup.OUT_OF_POSSESSION)
    assert attack is not None and defence is not None
    assert attack.network == "pass_network"
    assert (defence.network, defence.metrics) == ("defensive_chain", ["pass_volume"])
    assert defence.players[0].simulated == {"pass_volume": 0.3}
