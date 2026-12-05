"""Erişim anahtarı deposu: yerel JSON dosyası (geliştirme, `NF_RESULTS_BACKEND=parquet`).

Ürün deposu MongoDB'dir (`nf_storage.mongo.ApiKeyMongoStore`). Arayüz
`nf_storage.protocols.ApiKeyStore`; ham anahtar saklanmaz, yalnızca SHA-256 özeti.
"""

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

FIELDS = ("key_id", "key_hash", "tenant_id", "label", "created_at")
_TENANT_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_HASH_RE = re.compile(r"^[0-9a-f]{64}$")


def validate_record(record: Mapping[str, Any]) -> dict[str, str]:
    """Kaydı yalnızca bilinen alanlarla, doğrulanmış olarak döner."""
    missing = [f for f in FIELDS if not record.get(f)]
    if missing:
        raise ValueError(f"anahtar kaydında eksik alan: {missing}")
    out = {f: str(record[f]) for f in FIELDS}
    if not _TENANT_RE.match(out["tenant_id"]):
        raise ValueError(f"geçersiz kiracı kimliği: {out['tenant_id']!r}")
    if not _HASH_RE.match(out["key_hash"]) or not out["key_hash"].startswith(out["key_id"]):
        raise ValueError("anahtar özeti geçersiz (64 haneli küçük onaltılık, key_id öneki)")
    return out


class ApiKeyFileStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def _load(self) -> list[dict[str, str]]:
        if not self.path.exists():
            return []
        records: list[dict[str, str]] = json.loads(self.path.read_text(encoding="utf-8"))
        return records

    def _save(self, records: list[dict[str, str]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)  # yarım yazılmış dosya kalmasın

    def add(self, record: Mapping[str, Any]) -> None:
        rec = validate_record(record)
        records = self._load()
        if any(r["key_hash"] == rec["key_hash"] or r["key_id"] == rec["key_id"] for r in records):
            raise ValueError("bu anahtar zaten var")
        self._save([*records, rec])

    def find(self, key_hash: str) -> dict[str, Any] | None:
        return next((dict(r) for r in self._load() if r["key_hash"] == key_hash), None)

    def list(self) -> list[dict[str, Any]]:
        return [dict(r) for r in self._load()]

    def remove(self, key_id: str) -> int:
        records = self._load()
        kept = [r for r in records if r["key_id"] != key_id]
        if len(kept) != len(records):
            self._save(kept)
        return len(records) - len(kept)
