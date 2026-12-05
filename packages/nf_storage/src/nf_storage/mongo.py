"""MongoDB deposu (ADR 0001): sonuç katmanı. Kanonik ve graf katmanı Parquet + DuckDB'de kalır.

- Bağlantı bilgisi ortamdan veya `.env`'den (`MONGODB_URI`, `MONGODB_DB`); koda/depoya girmez.
- Her belgede `tenant_id` var; tüm okuma/yazma depo içinde kiracıyla filtrelenir. Kiracısız sorgu
  yolu yoktur.
- Koleksiyonlar `results_<ad>`. `write`, Parquet deposundaki gibi "yenile" demektir: yalnızca bu
  kiracının bu koleksiyondaki belgeleri silinip yeniden yazılır.
"""

import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pymongo import ASCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from nf_storage.api_keys import validate_record

_NAME_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_RESERVED = ("_id", "tenant_id", "_seq")
_INDEX_KEYS = ("player_id", "team_id")  # varsa (tenant_id, anahtar) indeksi
PREFIX = "results_"
API_KEYS = "api_keys"  # kiracısız: anahtar özetiyle aranır (sonuç koleksiyonu değil)


def read_env_file(path: Path) -> dict[str, str]:
    """Basit `.env` okuyucu: `AD=değer`, `#` yorum, tırnaklar soyulur. Dosya yoksa boş."""
    if not path.exists():
        return {}
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = (part.strip() for part in line.split("=", 1))
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


@dataclass(frozen=True)
class MongoSettings:
    uri: str = field(repr=False)  # şifre içerir; repr/log'a çıkmaz
    db: str

    @classmethod
    def from_env(
        cls, environ: Mapping[str, str] | None = None, env_file: Path = Path(".env")
    ) -> "MongoSettings":
        """Önce süreç ortamı, sonra `.env`."""
        merged = read_env_file(env_file) | dict(os.environ if environ is None else environ)
        uri, db = merged.get("MONGODB_URI", ""), merged.get("MONGODB_DB", "")
        if not uri:
            raise ValueError("MONGODB_URI tanımlı değil (ortam değişkeni veya .env)")
        if not _NAME_RE.match(db):
            raise ValueError(f"MONGODB_DB tanımsız veya geçersiz: {db!r}")
        return cls(uri=uri, db=db)

    def connect(self, timeout_ms: int = 15_000) -> Database[dict[str, Any]]:
        client: MongoClient[dict[str, Any]] = MongoClient(
            self.uri, serverSelectionTimeoutMS=timeout_ms, appname="netfootball", tz_aware=True
        )
        return client.get_database(self.db)


def ping(db: Database[Any]) -> bool:
    return bool(db.client.admin.command("ping").get("ok"))


class ResultMongoStore:
    def __init__(self, db: Database[Any], tenant_id: str) -> None:
        if not _NAME_RE.match(tenant_id):
            raise ValueError(f"geçersiz kiracı kimliği: {tenant_id!r}")
        self.db = db
        self.tenant_id = tenant_id

    def _collection(self, name: str) -> Any:
        if not _NAME_RE.match(name):
            raise ValueError(f"geçersiz koleksiyon adı: {name!r}")
        return self.db[PREFIX + name]

    def write(self, collection: str, rows: Sequence[Mapping[str, Any]]) -> int:
        """Bu kiracının koleksiyondaki belgelerini `rows` ile değiştirir; yazılan sayıyı verir."""
        coll = self._collection(collection)
        docs = []
        for i, row in enumerate(rows):
            clash = [k for k in _RESERVED if k in row]
            if clash:
                raise ValueError(f"satırda ayrılmış alan var: {clash} (tenant_id depoca yazılır)")
            docs.append({**row, "tenant_id": self.tenant_id, "_seq": i})
        coll.create_index([("tenant_id", ASCENDING), ("_seq", ASCENDING)])
        for key in _INDEX_KEYS:
            if docs and key in docs[0]:
                coll.create_index([("tenant_id", ASCENDING), (key, ASCENDING)])
        coll.delete_many({"tenant_id": self.tenant_id})
        if docs:
            coll.insert_many(docs, ordered=False)
        return len(docs)

    def read(self, collection: str, where: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
        """Bu kiracının belgeleri, yazılış sırasıyla. `where` kiracı filtresini ezemez (üst düzeyde
        ayrılmış alan reddedilir; iç içe operatörler kiracı koşuluyla VE'lenir)."""
        clash = [k for k in _RESERVED if k in (where or {})]
        if clash:
            raise ValueError(f"filtrede ayrılmış alan: {clash} (tenant_id depoca eklenir)")
        query = {**(where or {}), "tenant_id": self.tenant_id}
        cursor = self._collection(collection).find(query, {"_id": 0, "tenant_id": 0})
        rows = sorted(cursor, key=lambda d: d.get("_seq", 0))
        for r in rows:
            r.pop("_seq", None)
        return rows


class ApiKeyMongoStore:
    """Erişim anahtarları (`api_keys`); arayüz `nf_storage.protocols.ApiKeyStore`. Yalnızca özet
    saklanır; `key_hash` ve `key_id` benzersiz indekslidir."""

    def __init__(self, db: Database[Any]) -> None:
        self.coll = db[API_KEYS]

    def add(self, record: Mapping[str, Any]) -> None:
        rec = validate_record(record)
        self.coll.create_index([("key_hash", ASCENDING)], unique=True)
        self.coll.create_index([("key_id", ASCENDING)], unique=True)
        try:
            self.coll.insert_one(dict(rec))
        except DuplicateKeyError as exc:
            raise ValueError("bu anahtar zaten var") from exc

    def find(self, key_hash: str) -> dict[str, Any] | None:
        found: dict[str, Any] | None = self.coll.find_one({"key_hash": key_hash}, {"_id": 0})
        return found

    def list(self) -> list[dict[str, Any]]:
        return list(self.coll.find({}, {"_id": 0}).sort("created_at", ASCENDING))

    def remove(self, key_id: str) -> int:
        return int(self.coll.delete_many({"key_id": key_id}).deleted_count)
