import json
import zipfile
from pathlib import Path
from typing import Any

from nf_adapters.wyscout.download import store_download
from nf_adapters.wyscout.raw import WyscoutOpenData


def _write(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data), encoding="utf-8")


def test_reads_area_files(tmp_path: Path, raw_match: dict[str, Any], raw_events: list[Any]) -> None:
    _write(tmp_path / "matches_Testland.json", [raw_match])
    _write(tmp_path / "events_Testland.json", raw_events)
    _write(tmp_path / "players.json", [{"wyId": 11, "role": {"code2": "GK"}}, {"wyId": 12}])
    _write(tmp_path / "teams.json", [{"wyId": 1, "name": "Home"}])
    _write(tmp_path / "competitions.json", [{"wyId": 364, "name": "Test", "area": {}}])

    data = WyscoutOpenData(tmp_path)
    assert data.areas() == ["Testland"]
    assert [m["wyId"] for m in data.matches("Testland")] == [1000]
    by_match = data.events_by_match("Testland")
    assert list(by_match) == [1000] and len(by_match[1000]) == len(raw_events)
    assert data.roles() == {11: "GK"}
    assert data.teams()[0]["name"] == "Home"
    assert data.competitions()[0]["wyId"] == 364


def test_store_download_extracts_zip_and_names_json(tmp_path: Path) -> None:
    archive = tmp_path / "x.download"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("matches_A.json", "[]")
    store_download(archive, "matches", tmp_path)
    assert (tmp_path / "matches_A.json").exists()

    plain = tmp_path / "y.download"
    plain.write_text("[]", encoding="utf-8")
    store_download(plain, "teams", tmp_path)
    assert (tmp_path / "teams.json").read_text(encoding="utf-8") == "[]"
