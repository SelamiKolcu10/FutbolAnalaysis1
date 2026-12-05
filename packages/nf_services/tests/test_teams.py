"""TeamService: sonuç deposundaki takım listesini ada göre sıralı ve tipli sunar."""

from pathlib import Path

from nf_services import TeamOut, TeamService
from nf_storage.results import ResultParquetStore


def test_teams_sorted_by_name(tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    store.write(
        "teams",
        [
            {
                "team_id": "wyscout:2",
                "name": "Wolves",
                "competition_id": "c",
                "competition_name": "L",
                "season": "s",
                "players": 20,
            },
            {
                "team_id": "wyscout:1",
                "name": "Arsenal",
                "competition_id": "c",
                "competition_name": "L",
                "season": "s",
                "players": 25,
            },
        ],
    )
    teams = TeamService(store).list()
    assert [t.name for t in teams] == ["Arsenal", "Wolves"]
    assert isinstance(teams[0], TeamOut) and teams[0].players == 25


def test_teams_empty_when_not_published(tmp_path: Path) -> None:
    assert TeamService(ResultParquetStore(tmp_path, tenant_id="club_a")).list() == []
