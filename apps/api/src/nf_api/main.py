"""Üretim giriş noktası: `uv run uvicorn nf_api.main:app`.

Depo ortamdan seçilir: `NF_RESULTS_BACKEND=mongo` (varsayılan; `.env`'deki `MONGODB_URI`,
`MONGODB_DB`) veya `parquet` (`NF_RESULTS_ROOT`, varsayılan `data/results`). Mongo istemcisi tek
olup tüm kiracılarca paylaşılır; kiracı ayrımı depo katmanında zorunludur.
"""

import os
from pathlib import Path

from fastapi import FastAPI

from nf_api.app import StoreFactory, create_app
from nf_storage.mongo import MongoSettings, ResultMongoStore, ping
from nf_storage.results import ResultParquetStore


def build_app() -> FastAPI:
    backend = os.environ.get("NF_RESULTS_BACKEND", "mongo")
    if backend == "parquet":
        root = Path(os.environ.get("NF_RESULTS_ROOT", "data/results"))
        return create_app(lambda tenant: ResultParquetStore(root, tenant_id=tenant))
    if backend == "mongo":
        db = MongoSettings.from_env().connect()
        factory: StoreFactory = lambda tenant: ResultMongoStore(db, tenant_id=tenant)  # noqa: E731
        return create_app(factory, ping=lambda: ping(db))
    raise ValueError(f"NF_RESULTS_BACKEND bilinmiyor: {backend!r} (mongo | parquet)")


app = build_app()
