from pathlib import Path

import pytest

from nf_storage.results import ResultParquetStore


def test_roundtrip_nested_rows(tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="public")
    rows = [
        {"player_id": "p1", "zone_share": [0.5, 0.5], "top_links": [{"player_id": "p2", "w": 3.0}]},
        {"player_id": "p2", "zone_share": [1.0, 0.0], "top_links": []},
    ]
    path = store.write("role_profiles", rows)
    assert path == tmp_path / "public" / "role_profiles.parquet"
    back = store.read("role_profiles")
    assert back[0]["zone_share"] == [0.5, 0.5]
    assert back[0]["top_links"] == [{"player_id": "p2", "w": 3.0}]
    assert back[1]["top_links"] == []


def test_rejects_path_tricks(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="kiracı"):
        ResultParquetStore(tmp_path, tenant_id="../x")
    with pytest.raises(ValueError, match="koleksiyon"):
        ResultParquetStore(tmp_path, tenant_id="t").write("../x", [])


def test_read_with_equality_filter(tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="public")
    store.write("x", [{"p": "a", "t": 1}, {"p": "b", "t": 1}, {"p": "a", "t": 2}])
    assert store.read("x", {"p": "a"}) == [{"p": "a", "t": 1}, {"p": "a", "t": 2}]
    assert store.read("x", {"p": "a", "t": 2}) == [{"p": "a", "t": 2}]
    assert store.read("x", {"p": "z"}) == []


def test_missing_collection_reads_empty(tmp_path: Path) -> None:
    assert ResultParquetStore(tmp_path, tenant_id="public").read("yok") == []
