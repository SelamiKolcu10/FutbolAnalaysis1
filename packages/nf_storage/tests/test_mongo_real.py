"""Gerçek MongoDB (`.env`): bağlantı, yaz/oku, kiracı izolasyonu. Yalnızca rastgele test kiracısının
belgelerine dokunur ve sonunda onları siler. Çalıştır: `uv run pytest -m real_db`."""

import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from pymongo.database import Database

from nf_storage.mongo import PREFIX, ApiKeyMongoStore, MongoSettings, ResultMongoStore, ping

pytestmark = pytest.mark.real_db
COLLECTION = "healthcheck"


@pytest.fixture(scope="module")
def db() -> Iterator[Database[Any]]:
    database = MongoSettings.from_env().connect()
    yield database
    database.client.close()


@pytest.fixture
def tenants(db: Database[Any]) -> Iterator[list[str]]:
    made = [f"test_{uuid.uuid4().hex[:12]}" for _ in range(2)]
    yield made
    db[PREFIX + COLLECTION].delete_many({"tenant_id": {"$in": made}})


def test_ping(db: Database[Any]) -> None:
    assert ping(db)


def test_write_read_isolated(db: Database[Any], tenants: list[str]) -> None:
    a, b = (ResultMongoStore(db, tenant_id=t) for t in tenants)
    rows = [{"player_id": f"p{i}", "values": [i, i + 0.5], "nested": {"k": i}} for i in range(5)]
    assert a.write(COLLECTION, rows) == 5
    b.write(COLLECTION, rows[:2])
    assert a.read(COLLECTION) == rows
    assert len(b.read(COLLECTION)) == 2
    assert a.read(COLLECTION, {"player_id": "p3"}) == [rows[3]]


def test_api_key_store_roundtrip(db: Database[Any]) -> None:
    """Gerçek Atlas'ta benzersiz indeksler ve iptal; yalnızca rastgele test kaydına dokunur."""
    digest = uuid.uuid4().hex + uuid.uuid4().hex
    record = {
        "key_id": digest[:12],
        "key_hash": digest,
        "tenant_id": f"test_{digest[:8]}",
        "label": "real_db testi",
        "created_at": "2026-12-06T00:00:00+00:00",
    }
    store = ApiKeyMongoStore(db)
    try:
        store.add(record)
        assert store.find(digest) == record
        with pytest.raises(ValueError, match="zaten var"):
            store.add(record)
    finally:
        assert store.remove(record["key_id"]) == 1
    assert store.find(digest) is None
