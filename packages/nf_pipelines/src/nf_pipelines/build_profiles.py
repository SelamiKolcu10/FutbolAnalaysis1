"""Ligdeki her takım ve faz grubu için rol profillerini üretir, sonuç katmanına yazar.

Kullanım:
    uv run python -m nf_pipelines.build_profiles --competition wyscout:364

Çıktı: `--backend parquet` → `<results>/<kiracı>/role_profiles.parquet` (git'e girmez);
`--backend mongo` → MongoDB `results_role_profiles` (`.env`). Bölge payları
`nf_core.DEFAULT_GRID.zones()` sırasıyladır.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from nf_core import MatchData, Player
from nf_engines import PhaseGroup
from nf_engines.role import RoleRequest, role_profiles
from nf_pipelines.result_stores import BACKENDS, open_result_store
from nf_storage.canonical import CanonicalParquetStore


def profile_rows(
    league: Sequence[MatchData],
    groups: Sequence[PhaseGroup],
    names: dict[str, str],
    min_minutes: float = 0.0,
) -> list[dict[str, Any]]:
    teams = sorted(
        {md.match.home_team_id for md in league} | {md.match.away_team_id for md in league}
    )
    rows = []
    for team in teams:
        for group in groups:
            result = role_profiles(
                league, RoleRequest(team_id=team, phase_group=group, min_minutes=min_minutes)
            )
            prov = result.provenance
            for p in result.profiles:
                row = p.model_dump(mode="json")
                row["player_name"] = names.get(p.player_id, p.player_id)
                row["data_version"] = prov.data_version
                row["algorithm_version"] = prov.algorithm_version
                row["provenance_key"] = prov.cache_key()
                rows.append(row)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--results", type=Path, default=Path("data/results"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--competition", default="wyscout:364")
    parser.add_argument("--min-minutes", type=float, default=0.0)
    parser.add_argument("--backend", choices=BACKENDS, default="parquet")
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    league = store.read_all_match_data(args.competition)
    names = {p.player_id: p.name for p in store.read("players") if isinstance(p, Player)}
    rows = profile_rows(league, list(PhaseGroup), names, args.min_minutes)
    out = open_result_store(args.backend, results_root=args.results, tenant=args.tenant)
    out.write("role_profiles", rows)
    print(f"{len(rows)} profil yazıldı ({args.backend}, kiracı {args.tenant})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
