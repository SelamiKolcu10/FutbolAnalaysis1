"""Yerel Parquet sonuçlarını (`data/results/<kiracı>/*.parquet`) MongoDB sonuç katmanına yayımlar.

Kullanım:
    uv run python -m nf_pipelines.publish_results                  # tüm koleksiyonlar
    uv run python -m nf_pipelines.publish_results --collection role_profiles

Bağlantı `.env`'den (`MONGODB_URI`, `MONGODB_DB`). Her koleksiyonda yalnızca bu kiracının
belgeleri yenilenir.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from nf_storage.mongo import MongoSettings, ResultMongoStore
from nf_storage.results import ResultParquetStore


def publish(
    local: ResultParquetStore, remote: ResultMongoStore, collections: Sequence[str] | None = None
) -> dict[str, int]:
    """Koleksiyonları yerelden uzağa kopyalar; koleksiyon → yazılan belge sayısı."""
    names = (
        sorted(collections) if collections else sorted(p.stem for p in local.base.glob("*.parquet"))
    )
    return {name: remote.write(name, local.read(name)) for name in names}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("data/results"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--collection", action="append", dest="collections")
    args = parser.parse_args(argv)

    local = ResultParquetStore(args.results, tenant_id=args.tenant)
    remote = ResultMongoStore(MongoSettings.from_env().connect(), tenant_id=args.tenant)
    counts = publish(local, remote, args.collections)
    if not counts:
        print(f"yayımlanacak sonuç yok: {local.base}")
        return 1
    for name, n in counts.items():
        print(f"{name}: {n} belge → MongoDB (kiracı {args.tenant})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
