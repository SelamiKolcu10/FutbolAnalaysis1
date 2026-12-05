"""MongoDB sonuç deposu: mongomock üzerinde sözleşme testleri (gerçek Atlas: test_mongo_real.py)."""

from pathlib import Path

import mongomock
import pytest

from nf_storage.mongo import MongoSettings, ResultMongoStore, read_env_file
from nf_storage.results import ResultParquetStore, ResultStore

ROWS = [
    {"player_id": "p1", "team_id": "t1", "zone_share": [0.5, 0.5], "links": [{"to": "p2"}]},
    {"player_id": "p2", "team_id": "t1", "zone_share": [1.0, 0.0], "links": []},
]


@pytest.fixture
def db() -> mongomock.Database:
    return mongomock.MongoClient().get_database("nf_test")


def test_env_file_parsing(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text(
        '# yorum\nMONGODB_URI="mongodb+srv://u:p@x.example/?a=1"\nMONGODB_DB = nf\n\nBOS=\n',
        encoding="utf-8",
    )
    values = read_env_file(env)
    assert values == {
        "MONGODB_URI": "mongodb+srv://u:p@x.example/?a=1",
        "MONGODB_DB": "nf",
        "BOS": "",
    }
    assert read_env_file(tmp_path / "yok.env") == {}


def test_settings_prefer_process_env_and_hide_secret(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text("MONGODB_URI=mongodb://dosya\nMONGODB_DB=dosya_db\n", encoding="utf-8")
    s = MongoSettings.from_env({"MONGODB_DB": "ortam_db"}, env_file=env)
    assert (s.uri, s.db) == ("mongodb://dosya", "ortam_db")
    assert "dosya" not in repr(s)  # bağlantı dizesi (şifre) loglara sızmaz
    with pytest.raises(ValueError, match="MONGODB_URI"):
        MongoSettings.from_env({}, env_file=tmp_path / "yok.env")


def test_roundtrip_strips_internal_fields(db: mongomock.Database) -> None:
    store = ResultMongoStore(db, tenant_id="public")
    assert store.write("role_profiles", ROWS) == 2
    back = store.read("role_profiles")
    assert back == ROWS  # _id ve tenant_id dışarı çıkmaz, sıra korunur
    assert db["results_role_profiles"].count_documents({"tenant_id": "public"}) == 2


def test_tenant_isolation_and_refresh(db: mongomock.Database) -> None:
    a, b = ResultMongoStore(db, tenant_id="club_a"), ResultMongoStore(db, tenant_id="club_b")
    a.write("role_profiles", ROWS)
    b.write("role_profiles", ROWS[:1])
    assert len(a.read("role_profiles")) == 2 and len(b.read("role_profiles")) == 1
    a.write("role_profiles", ROWS[1:])  # yenileme yalnızca kendi belgelerini değiştirir
    assert [r["player_id"] for r in a.read("role_profiles")] == ["p2"]
    assert [r["player_id"] for r in b.read("role_profiles")] == ["p1"]


def test_filtered_read_cannot_escape_tenant(db: mongomock.Database) -> None:
    a, b = ResultMongoStore(db, tenant_id="club_a"), ResultMongoStore(db, tenant_id="club_b")
    a.write("role_profiles", ROWS)
    b.write("role_profiles", ROWS)
    assert [r["player_id"] for r in a.read("role_profiles", {"player_id": "p2"})] == ["p2"]
    # filtre kiracıyı ezemez: açıkça reddedilir; $or gibi iç içe denemeler de kiracıyla VE'lenir
    with pytest.raises(ValueError, match="tenant_id"):
        a.read("role_profiles", {"tenant_id": "club_b"})
    sneaky = a.read("role_profiles", {"$or": [{"tenant_id": "club_b"}, {"player_id": "p1"}]})
    assert [r["player_id"] for r in sneaky] == ["p1"]


def test_rejects_bad_names_and_reserved_fields(db: mongomock.Database) -> None:
    with pytest.raises(ValueError, match="kiracı"):
        ResultMongoStore(db, tenant_id="../x")
    store = ResultMongoStore(db, tenant_id="t")
    with pytest.raises(ValueError, match="koleksiyon"):
        store.write("a.b", [])
    with pytest.raises(ValueError, match="tenant_id"):
        store.write("x", [{"tenant_id": "baska"}])


def test_indexes_include_tenant(db: mongomock.Database) -> None:
    store = ResultMongoStore(db, tenant_id="t")
    store.write("role_profiles", ROWS)
    keys = [list(ix["key"]) for ix in db["results_role_profiles"].list_indexes()]
    assert ["tenant_id"] in [k[:1] for k in keys]
    assert any(k[:2] == ["tenant_id", "player_id"] for k in keys)


def test_both_backends_satisfy_protocol(db: mongomock.Database, tmp_path: Path) -> None:
    stores: list[ResultStore] = [
        ResultMongoStore(db, tenant_id="t"),
        ResultParquetStore(tmp_path, tenant_id="t"),
    ]
    for s in stores:
        s.write("role_profiles", ROWS)
        assert [r["player_id"] for r in s.read("role_profiles")] == ["p1", "p2"]
