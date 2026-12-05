"""Üretim giriş noktası: `uv run uvicorn nf_api.main:app`.

Depo ortamdan seçilir: `NF_RESULTS_BACKEND=mongo` (varsayılan; `.env`'deki `MONGODB_URI`,
`MONGODB_DB`) veya `parquet` (`NF_RESULTS_ROOT`, varsayılan `data/results`). Mongo istemcisi tek
olup tüm kiracılarca paylaşılır; kiracı ayrımı depo katmanında zorunludur. Tarayıcıdan doğrudan
erişim için `NF_CORS_ORIGINS` (virgüllü köken listesi); geliştirmede Vite vekili kullanılır.
"""

import os
from pathlib import Path

from fastapi import FastAPI

from nf_api.app import StoreFactory, create_app
from nf_storage.mongo import MongoSettings, ResultMongoStore, ping
from nf_storage.results import ResultParquetStore


def cors_origins() -> list[str]:
    """`NF_CORS_ORIGINS`: virgülle ayrılmış izinli kökenler; boşsa CORS kapalı."""
    raw = os.environ.get("NF_CORS_ORIGINS", "")
    return [o.strip() for o in raw.split(",") if o.strip()]


def build_app() -> FastAPI:
    backend = os.environ.get("NF_RESULTS_BACKEND", "mongo")
    origins = cors_origins()
    if backend == "parquet":
        root = Path(os.environ.get("NF_RESULTS_ROOT", "data/results"))
        return create_app(
            lambda tenant: ResultParquetStore(root, tenant_id=tenant), cors_origins=origins
        )
    if backend == "mongo":
        db = MongoSettings.from_env().connect()
        factory: StoreFactory = lambda tenant: ResultMongoStore(db, tenant_id=tenant)  # noqa: E731
        return create_app(factory, ping=lambda: ping(db), cors_origins=origins)
    raise ValueError(f"NF_RESULTS_BACKEND bilinmiyor: {backend!r} (mongo | parquet)")


app = build_app()
