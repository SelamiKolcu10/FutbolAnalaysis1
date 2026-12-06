"""OpenAPI şemasını dosyaya yazar; `frontend/packages/api-client` tipleri bundan üretilir.

    uv run python -m nf_api.openapi_export [hedef]

Varsayılan hedef `frontend/packages/api-client/openapi.json`. Depoya bağlanmaz: şema yalnızca uç
imzalarından üretilir.
"""

import json
import sys
from pathlib import Path
from typing import Any

from nf_api.app import create_app
from nf_storage.protocols import ResultStore

DEFAULT_TARGET = Path("frontend/packages/api-client/openapi.json")


def _no_store(tenant: str) -> ResultStore:
    raise RuntimeError("şema dışa aktarımı depo kullanmaz")


def schema() -> dict[str, Any]:
    return create_app(_no_store, lambda _key: None).openapi()


def render() -> str:
    return json.dumps(schema(), indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    target = Path(args[0]) if args else DEFAULT_TARGET
    target.write_text(render(), encoding="utf-8", newline="\n")
    print(f"OpenAPI şeması yazıldı: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
