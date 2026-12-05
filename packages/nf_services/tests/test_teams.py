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


def test_teams_carry_country_and_old_rows_default_to_none(tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    base = {"competition_name": "L", "season": "s", "players": 1}
    store.write(
        "teams",
        [
            {
                "team_id": "wyscout:3",
                "name": "Bayern",
                "competition_id": "c:2",
                **base,
                "country": "Germany",
            },
            {
                "team_id": "wyscout:4",
                "name": "Celta",
                "competition_id": "c:3",
                **base,
                "country": None,
            },
        ],
    )
    teams = TeamService(store).list()
    assert [(t.name, t.country) for t in teams] == [("Bayern", "Germany"), ("Celta", None)]
    # Faz 5g öncesi yayınlanmış belgede alan hiç yok
    assert (
        TeamOut.model_validate({"team_id": "x", "name": "X", "competition_id": "c", **base}).country
        is None
    )
