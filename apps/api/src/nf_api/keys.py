"""Erişim anahtarı yönetimi (Faz 5j).

    uv run python -m nf_api.keys create --backend mongo --tenant <kiracı> --label "<kulüp, kişi>"
    uv run python -m nf_api.keys list   --backend mongo
    uv run python -m nf_api.keys revoke --backend mongo <key_id>

`--backend` zorunludur (üretim ile yerel karışmasın): `mongo` → `.env`'deki Atlas `api_keys`,
`parquet` → yerel dosya (`--keys-file`, varsayılan `NF_API_KEYS_FILE` veya
`data/auth/api_keys.json`; API `NF_RESULTS_BACKEND=parquet` ile bunu okur). Ham anahtar yalnızca
`create` çıktısında bir kez görünür; sunucu yalnızca özetini saklar.
"""

import argparse
import os
import sys
from pathlib import Path

from nf_services import AuthService
from nf_storage.api_keys import ApiKeyFileStore
from nf_storage.mongo import ApiKeyMongoStore, MongoSettings
from nf_storage.protocols import ApiKeyStore

BACKENDS = ("mongo", "parquet")


def default_keys_file() -> Path:
    return Path(os.environ.get("NF_API_KEYS_FILE", "data/auth/api_keys.json"))


def open_key_store(backend: str, keys_file: Path | None = None) -> ApiKeyStore:
    """Anahtar deposu sonuç deposunu izler: `mongo` → Atlas, `parquet` → yerel JSON dosyası."""
    if backend == "mongo":
        return ApiKeyMongoStore(MongoSettings.from_env().connect())
    if backend == "parquet":
        return ApiKeyFileStore(keys_file or default_keys_file())
    raise ValueError(f"anahtar deposu arka ucu bilinmiyor: {backend!r} {BACKENDS}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Erişim anahtarı yönetimi")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--backend", choices=BACKENDS, required=True)
    common.add_argument("--keys-file", type=Path, default=None)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create", parents=[common], help="yeni anahtar üret")
    create.add_argument("--tenant", required=True)
    create.add_argument("--label", required=True, help="kime verildi (kulüp, kişi)")
    sub.add_parser("list", parents=[common], help="anahtarları listele (özet gösterilmez)")
    revoke = sub.add_parser("revoke", parents=[common], help="anahtarı iptal et")
    revoke.add_argument("key_id")
    args = parser.parse_args(argv)

    auth = AuthService(open_key_store(args.backend, args.keys_file))
    if args.command == "create":
        issued = auth.issue(args.tenant, args.label)
        rec = issued.record
        print(
            f"Anahtar oluşturuldu: kiracı {rec['tenant_id']}, etiket {rec['label']!r}, "
            f"key_id {rec['key_id']}.\n"
            "Anahtar yalnızca şimdi gösteriliyor; güvenli bir yerde saklayın:"
        )
        print(issued.api_key)
        return 0
    if args.command == "list":
        records = auth.list()
        if not records:
            print("anahtar yok")
        for r in records:
            print(f"{r['key_id']}  {r['tenant_id']:<16} {r['created_at']}  {r['label']}")
        return 0
    removed = auth.revoke(args.key_id)
    print(f"iptal edildi: {args.key_id}" if removed else f"anahtar bulunamadı: {args.key_id}")
    return 0 if removed else 1


if __name__ == "__main__":
    sys.exit(main())
