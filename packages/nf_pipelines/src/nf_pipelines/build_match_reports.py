"""Yalnız `match_reports` koleksiyonunu üretir (Faz 7f): `build_profiles`'ın hafif yolu.

Kullanım:
    uv run python -m nf_pipelines.build_match_reports [--backend parquet|mongo]

Rol, benzerlik ve vazgeçilmezlik hesaplanmaz; ligler tek tek okunur (bellek), satırlar
`build_profiles` ile aynıdır (`match_report_rows`). Koleksiyon bir kez, tüm liglerle yazılır.
"""

import argparse
import sys
from pathlib import Path
from typing import Any

from nf_core import Player, Team
from nf_engines.match_report import match_reports
from nf_pipelines.build_profiles import competition_ids, match_report_rows
from nf_pipelines.result_stores import BACKENDS, open_result_store
from nf_storage.canonical import CanonicalParquetStore

COLLECTION = "match_reports"


def build_rows(store: CanonicalParquetStore, leagues: list[str]) -> list[dict[str, Any]]:
    players = [p for p in store.read("players") if isinstance(p, Player)]
    names = {p.player_id: p.name for p in players}
    short = {p.player_id: p.short_name for p in players if p.short_name}
    team_names = {t.team_id: t.name for t in store.read("teams") if isinstance(t, Team)}
    rows: list[dict[str, Any]] = []
    for competition_id in leagues:
        league = store.read_all_match_data(competition_id)
        rows += match_report_rows(
            match_reports(league),
            {md.match.match_id: md.match for md in league},
            names,
            short,
            team_names,
        )
        print(f"  {competition_id}: {len(league)} maç", flush=True)
        del league
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--results", type=Path, default=Path("data/results"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--backend", choices=BACKENDS, default="parquet")
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    leagues = competition_ids(store, None)
    if not leagues:
        print(f"kanonik depoda lig yok: {store.base}")
        return 1
    rows = build_rows(store, leagues)
    out = open_result_store(args.backend, results_root=args.results, tenant=args.tenant)
    out.write(COLLECTION, rows)
    print(f"{len(rows)} {COLLECTION} yazıldı ({args.backend}, kiracı {args.tenant})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
