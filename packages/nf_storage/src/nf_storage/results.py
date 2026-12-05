"""Sonuç katmanı: `ResultStore` arayüzü ve yerel Parquet uygulaması.

Ürün deposu MongoDB'dir (ADR 0001, `nf_storage.mongo.ResultMongoStore`); Parquet çevrimdışı
çalışma ve testler için kalır. Yerleşim: `<root>/<tenant_id>/<koleksiyon>.parquet`. Yeniden
yazmak dosyayı yeniler.
"""

import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Protocol

import pyarrow as pa
import pyarrow.parquet as pq

_NAME_RE = re.compile(r"^[A-Za-z0-9_-]+$")


class ResultStore(Protocol):
    """Kiracıya bağlı sonuç deposu: `write` koleksiyonu yeniler, `read` yazılış sırasıyla döner."""

    def write(self, collection: str, rows: Sequence[Mapping[str, Any]]) -> object: ...

    def read(self, collection: str) -> list[dict[str, Any]]: ...


class ResultParquetStore:
    def __init__(self, root: Path, tenant_id: str) -> None:
        if not _NAME_RE.match(tenant_id):
            raise ValueError(f"geçersiz kiracı kimliği: {tenant_id!r}")
        self.base = root / tenant_id

    def write(self, collection: str, rows: Sequence[Mapping[str, Any]]) -> Path:
        """JSON uyumlu satırları (iç içe liste/sözlük olabilir) tek dosyaya yazar."""
        if not _NAME_RE.match(collection):
            raise ValueError(f"geçersiz koleksiyon adı: {collection!r}")
        self.base.mkdir(parents=True, exist_ok=True)
        path = self.base / f"{collection}.parquet"
        pq.write_table(pa.Table.from_pylist([dict(r) for r in rows]), path)
        return path

    def read(self, collection: str) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = pq.read_table(self.base / f"{collection}.parquet").to_pylist()
        return rows
