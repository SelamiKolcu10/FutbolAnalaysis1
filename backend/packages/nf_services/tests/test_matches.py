"""MatchService: `match_reports` satırlarından maç listesi ve maç raporu."""

from pathlib import Path
from typing import Any

from nf_services import MatchService
from nf_storage.results import ResultParquetStore


def _row(
    match: str, team: str, opp: str, home: bool, kickoff: str, notable: list[str]
) -> dict[str, Any]:
    return {
        "match_id": match,
        "competition_id": "c",
        "kickoff": kickoff,
        "team_id": team,
        "team_name": team.upper(),
        "opponent_id": opp,
        "opponent_name": opp.upper(),
        "home": home,
        "goals_for": 2 if home else 1,
        "goals_against": 1 if home else 2,
        "indicators": [
            {
                "key": "passes",
                "value": 500.0,
                "season_mean": 450.0,
                "season_sd": 50.0,
                "z": 1.0,
                "n_matches": 37,
            },
            {
                "key": "shots",
                "value": 3.0,
                "season_mean": None,
                "season_sd": None,
                "z": None,
                "n_matches": 2,
            },
        ],
        "notable": notable,
        "standouts": [
            {
                "player_id": "p1",
                "player_name": "Pe",
                "player_short_name": None,
                "xt": 0.3,
                "passes": 40,
            }
        ],
        "windows": [
            {"start": 0, "end": 15, "xt": 0.2, "passes": 40},
            {"start": 90, "end": None, "xt": 0.0, "passes": 3},
        ],
        "hub_player_id": "p1",
        "hub_player_name": "Pe",
        "data_version": "dv",
        "algorithm_version": "1.0.0",
        "provenance_key": "k",
    }


def _store(tmp_path: Path) -> ResultParquetStore:
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    store.write(
        "match_reports",
        [
            _row("m1", "t1", "t2", True, "2018-01-01T15:00:00+00:00", []),
            _row("m1", "t2", "t1", False, "2018-01-01T15:00:00+00:00", ["passes"]),
            _row("m2", "t3", "t1", True, "2018-02-01T15:00:00+00:00", ["passes", "shots"]),
            _row("m2", "t1", "t3", False, "2018-02-01T15:00:00+00:00", ["shots"]),
        ],
    )
    return store


def test_team_matches_newest_first(tmp_path: Path) -> None:
    rows = MatchService(_store(tmp_path)).team_matches("t1")
    assert [(r.match_id, r.opponent_name, r.home, r.notable_count) for r in rows] == [
        ("m2", "T3", False, 1),
        ("m1", "T2", True, 0),
    ]
    assert MatchService(_store(tmp_path)).team_matches("t9") == []


def test_match_report_has_both_sides(tmp_path: Path) -> None:
    report = MatchService(_store(tmp_path)).match_report("m2")
    assert report is not None
    assert (report.home.team_id, report.away.team_id) == ("t3", "t1")
    assert report.home.indicators[1].z is None
    assert report.away.notable == ["shots"]
    assert report.home.standouts[0].player_name == "Pe"
    assert [(w.start, w.end) for w in report.home.windows] == [(0, 15), (90, None)]
    assert MatchService(_store(tmp_path)).match_report("m9") is None
