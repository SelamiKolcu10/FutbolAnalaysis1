"""ReportService: rol profilleri ve etkilerden rakip raporu."""

from pathlib import Path
from typing import Any

from nf_services import ReportService
from nf_storage.results import ResultParquetStore


def _profile(player: str, group: str, **kw: Any) -> dict[str, Any]:
    return {
        "player_id": player,
        "team_id": "t1",
        "phase_group": group,
        "position": "MD",
        "minutes": 2000.0,
        "actions_per90": 50.0,
        "zone_share": [1.0],
        "pagerank": 0.1,
        "hub": 0.1,
        "authority": 0.1,
        "betweenness": 0.0,
        "clustering": 0.2,
        "top_links": [],
        "triangles": [],
        "press_out_per90": 1.0,
        "press_in_per90": 1.0,
        "xt_per90": 0.1,
        "xt_net_per90": 0.05,
        "player_name": player.upper(),
        "player_short_name": None,
        "data_version": "dv",
        "algorithm_version": "1.2.0",
        "provenance_key": "k",
    } | kw


def _impact(
    player: str, group: str, network: str, value: dict[str, float], observed: dict[str, Any] | None
) -> dict[str, Any]:
    return {
        "team_id": "t1",
        "phase_group": group,
        "network": network,
        "player_id": player,
        "player_name": player.upper(),
        "player_short_name": None,
        "simulated": value,
        "observed": observed,
        "baseline": dict.fromkeys(value, 1.0),
        "data_version": "dv",
        "algorithm_version": "1.1.0",
        "provenance_key": "k",
    }


def _store(tmp_path: Path) -> ResultParquetStore:
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    store.write(
        "role_profiles",
        [
            _profile(
                "a",
                "in_possession",
                pagerank=0.3,
                xt_per90=0.05,
                top_links=[{"player_id": "b", "weight": 120.0}],
            ),
            _profile(
                "b",
                "in_possession",
                pagerank=0.2,
                xt_per90=0.4,
                top_links=[{"player_id": "a", "weight": 120.0}, {"player_id": "c", "weight": 40.0}],
            ),
            _profile("c", "in_possession", pagerank=0.9, minutes=300.0),  # az dakika: dışarıda
            _profile("g", "in_possession", pagerank=0.8, position="GK"),  # kaleci: dışarıda
            _profile("a", "out_of_possession", press_out_per90=0.5),
            _profile("b", "out_of_possession", press_out_per90=2.5),
        ],
    )
    observed = {"n_absent": 4, "n_present": 30, "effect": {"global_efficiency": 0.05}}
    store.write(
        "impacts",
        [
            _impact(
                "a",
                "in_possession",
                "pass_network",
                {"global_efficiency": 0.1, "pass_volume": 0.2},
                observed,
            ),
            _impact(
                "b",
                "in_possession",
                "pass_network",
                {"global_efficiency": 0.02, "pass_volume": 0.1},
                None,
            ),
            _impact("a", "out_of_possession", "defensive_chain", {"pass_volume": 0.05}, None),
            _impact("b", "out_of_possession", "defensive_chain", {"pass_volume": 0.3}, None),
        ],
    )
    store.write(
        "replacements",
        [
            {
                "team_id": "t1",
                "player_id": "a",
                "position": "MD",
                "likely": [
                    {
                        "player_id": "e",
                        "player_name": "Eli Ek",
                        "player_short_name": "E. Ek",
                        "position": "MD",
                        "minutes": 500.0,
                    }
                ],
                "observed": [],
                "ambiguous": 0,
                "data_version": "dv",
                "algorithm_version": "1.0.0",
                "provenance_key": "k",
            }
        ],
    )
    return store


def test_sections_rank_by_metric_and_filter_minutes_and_keepers(tmp_path: Path) -> None:
    report = ReportService(_store(tmp_path)).team_report("t1")
    assert report is not None
    sections = {s.key: s for s in report.sections}
    assert list(sections) == [
        "build_up",
        "threat",
        "press",
        "dependency_attack",
        "dependency_defence",
    ]
    assert [p.player_id for p in sections["build_up"].players] == ["a", "b"]
    assert [p.player_id for p in sections["threat"].players] == ["b", "a"]
    assert [p.player_id for p in sections["press"].players] == ["b", "a"]
    attack = sections["dependency_attack"].players[0]
    assert (attack.player_id, attack.value, attack.observed, attack.observed_absent) == (
        "a",
        0.1,
        0.05,
        4,
    )
    assert attack.replacement_name == "E. Ek"
    assert [p.player_id for p in sections["dependency_defence"].players] == ["b", "a"]
    assert sections["dependency_defence"].metric == "pass_volume"


def test_key_link_is_strongest_pair_once(tmp_path: Path) -> None:
    report = ReportService(_store(tmp_path)).team_report("t1")
    assert report is not None and report.key_link is not None
    link = report.key_link
    assert {link.source_id, link.target_id} == {"a", "b"} and link.passes == 120.0


def test_missing_team_is_none(tmp_path: Path) -> None:
    assert ReportService(_store(tmp_path)).team_report("t9") is None
