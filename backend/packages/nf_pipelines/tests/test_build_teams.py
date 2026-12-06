from pathlib import Path

from nf_pipelines.build_teams import main
from nf_storage.results import ResultParquetStore

ROW = {
    "team_id": "wyscout:1612",
    "name": "Liverpool",
    "competition_id": "c",
    "competition_name": "L",
    "season": "s",
    "players": 20,
}


def test_adds_identity_and_keeps_other_fields(tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="public")
    store.write("teams", [ROW, {**ROW, "team_id": "x:9", "name": "Nine FC"}])
    assert main(["--results", str(tmp_path)]) == 0
    rows = store.read("teams")
    assert rows[0] == {
        **ROW,
        "code": "LIV",
        "primary_color": "#c8102e",
        "secondary_color": "#ffffff",
    }
    assert rows[1]["code"] == "NIN" and rows[1]["players"] == 20


def test_empty_collection_fails(tmp_path: Path) -> None:
    assert main(["--results", str(tmp_path)]) == 1
