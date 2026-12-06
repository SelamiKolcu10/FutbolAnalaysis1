"""Sonuç deposu seçimi: `parquet` (yerel, `data/results/`) veya `mongo` (`.env`, ADR 0001)."""

from pathlib import Path

from nf_storage.mongo import MongoSettings, ResultMongoStore
from nf_storage.results import ResultParquetStore, ResultStore

BACKENDS = ("parquet", "mongo")


def open_result_store(backend: str, *, results_root: Path, tenant: str) -> ResultStore:
    if backend == "parquet":
        return ResultParquetStore(results_root, tenant_id=tenant)
    if backend == "mongo":
        return ResultMongoStore(MongoSettings.from_env().connect(), tenant_id=tenant)
    raise ValueError(f"bilinmeyen sonuç deposu arka ucu: {backend!r} (seçenekler: {BACKENDS})")
