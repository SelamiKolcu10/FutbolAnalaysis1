"""Erişim anahtarı depoları: dosya ve MongoDB (mongomock) aynı sözleşmeyi sağlar."""

from collections.abc import Callable
from pathlib import Path

import mongomock
import pytest

from nf_storage.api_keys import ApiKeyFileStore
from nf_storage.mongo import API_KEYS, ApiKeyMongoStore
from nf_storage.protocols import ApiKeyStore


def _record(n: int, tenant: str = "club_a") -> dict[str, str]:
    h = (f"{n:x}" * 64)[:64]
    return {
        "key_id": h[:12],
        "key_hash": h,
        "tenant_id": tenant,
        "label": f"anahtar {n}",
        "created_at": "2026-12-06T10:00:00+00:00",
    }


def _file(tmp_path: Path) -> ApiKeyStore:
    return ApiKeyFileStore(tmp_path / "auth" / "api_keys.json")


def _mongo(tmp_path: Path) -> ApiKeyStore:
    return ApiKeyMongoStore(mongomock.MongoClient().get_database("nf_test"))


STORES = pytest.mark.parametrize("make", [_file, _mongo], ids=["file", "mongo"])


@STORES
def test_add_find_list_remove(make: Callable[[Path], ApiKeyStore], tmp_path: Path) -> None:
    store = make(tmp_path)
    assert store.find(_record(1)["key_hash"]) is None
    assert store.list() == []
    store.add(_record(1))
    store.add(_record(2, tenant="club_b"))
    assert store.find(_record(2)["key_hash"]) == _record(2, tenant="club_b")
    assert [r["key_id"] for r in store.list()] == [_record(1)["key_id"], _record(2)["key_id"]]
    assert store.remove(_record(1)["key_id"]) == 1
    assert store.find(_record(1)["key_hash"]) is None
    assert store.remove(_record(1)["key_id"]) == 0
    assert len(store.list()) == 1


@STORES
def test_rejects_duplicates_and_bad_records(
    make: Callable[[Path], ApiKeyStore], tmp_path: Path
) -> None:
    store = make(tmp_path)
    store.add(_record(1))
    with pytest.raises(ValueError, match="zaten var"):
        store.add(_record(1))
    with pytest.raises(ValueError, match="zaten var"):  # iptal tek anahtarı silmeli
        store.add(_record(1) | {"key_hash": _record(1)["key_id"] + "f" * 52})
    with pytest.raises(ValueError, match="kiracı"):
        store.add(_record(3, tenant="../x"))
    with pytest.raises(ValueError, match="eksik"):
        store.add({k: v for k, v in _record(4).items() if k != "label"})
    with pytest.raises(ValueError, match="özet"):
        store.add(_record(5) | {"key_hash": "kısa"})


def test_file_store_persists_across_instances(tmp_path: Path) -> None:
    path = tmp_path / "auth" / "api_keys.json"
    ApiKeyFileStore(path).add(_record(1))
    assert ApiKeyFileStore(path).find(_record(1)["key_hash"]) == _record(1)
    assert "anahtar 1" in path.read_text(encoding="utf-8")


def test_mongo_store_indexes_hash_uniquely() -> None:
    db = mongomock.MongoClient().get_database("nf_test")
    ApiKeyMongoStore(db).add(_record(1))
    indexes = {tuple(ix["key"]): ix.get("unique", False) for ix in db[API_KEYS].list_indexes()}
    assert indexes[("key_hash",)] is True
    assert indexes[("key_id",)] is True
