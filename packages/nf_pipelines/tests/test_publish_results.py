"""Parquet sonuçlarını MongoDB'ye taşıma ve sonuç deposu seçimi."""

from pathlib import Path

import mongomock
import pytest

from nf_pipelines.publish_results import publish
from nf_pipelines.result_stores import open_result_store
from nf_storage.mongo import ResultMongoStore
from nf_storage.results import ResultParquetStore

ROWS = [{"player_id": "p1", "zone_share": [0.25, 0.75]}, {"player_id": "p2", "zone_share": []}]


def test_publish_copies_every_collection(tmp_path: Path) -> None:
    local = ResultParquetStore(tmp_path, tenant_id="public")
    local.write("role_profiles", ROWS)
    local.write("other", ROWS[:1])
    remote = ResultMongoStore(mongomock.MongoClient().get_database("x"), tenant_id="public")
    assert publish(local, remote) == {"other": 1, "role_profiles": 2}
    assert remote.read("role_profiles") == ROWS
    assert publish(local, remote, ["other"]) == {"other": 1}


def test_open_result_store_parquet_and_unknown(tmp_path: Path) -> None:
    store = open_result_store("parquet", results_root=tmp_path, tenant="public")
    assert isinstance(store, ResultParquetStore)
    with pytest.raises(ValueError, match="arka uc"):
        open_result_store("sqlite", results_root=tmp_path, tenant="public")
