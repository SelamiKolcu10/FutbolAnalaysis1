"""Yalnız `teams` koleksiyonuna görsel kimlik ekler (Faz 9): `build_profiles`'ın hafif yolu.

Kullanım:
    uv run python -m nf_pipelines.build_teams [--backend parquet|mongo]

Mevcut `teams` satırları okunur, her birine `code`, `primary_color`, `secondary_color`
(`nf_adapters.wyscout.team_identity`) eklenir ve koleksiyon yeniden yazılır; diğer alanlar aynen
kalır. Kanonik veri okunmaz, motor koşmaz (saniyeler sürer).
"""

import argparse
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from nf_adapters.wyscout.team_identity import identity_for
from nf_pipelines.result_stores import BACKENDS, open_result_store

COLLECTION = "teams"


def with_identity(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for row in rows:
        r = {k: v for k, v in row.items() if k != "_id"}
        r.update(identity_for(str(r["team_id"]), str(r.get("name") or r["team_id"])).model_dump())
        out.append(r)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("data/results"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--backend", choices=BACKENDS, default="parquet")
    args = parser.parse_args(argv)

    store = open_result_store(args.backend, results_root=args.results, tenant=args.tenant)
    rows = store.read(COLLECTION)
    if not rows:
        print(
            f"{COLLECTION} koleksiyonu boş ({args.backend}, kiracı {args.tenant}); "
            "önce build_profiles"
        )
        return 1
    store.write(COLLECTION, with_identity(rows))
    print(f"{len(rows)} takıma kimlik yazıldı ({args.backend}, kiracı {args.tenant})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
