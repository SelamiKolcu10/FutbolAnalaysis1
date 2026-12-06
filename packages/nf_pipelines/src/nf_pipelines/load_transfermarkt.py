"""Transfermarkt açık veri setini kanonik katmana yükler (transferler, piyasa değerleri).

Önce dosyaları indir (CC0, https://github.com/dcaribou/transfermarkt-datasets):
`players`, `clubs`, `transfers`, `player_valuations` (.csv veya .csv.gz)
→ `data/raw/transfermarkt/`.

Kullanım:
    uv run python -m nf_pipelines.load_transfermarkt

Kimlikler kanonik oyuncu/kulüplere eşlenir (ad + doğum tarihi; kulüp adı). Yalnızca oyuncusu
eşlenen veya iki kulübü de eşlenen transferler ve eşlenen oyuncuların değerleri yazılır.
"""

import argparse
import sys
from pathlib import Path

from nf_adapters.transfermarkt import (
    load_clubs,
    load_players,
    load_transfers,
    load_valuations,
    match_players,
    match_teams,
    remap_transfers,
)
from nf_adapters.transfermarkt.license import OPEN_DATA_LICENSE, SOURCE
from nf_core import DatasetRecord, Player, Team
from nf_storage.canonical import CanonicalParquetStore


def _find(raw: Path, name: str) -> Path:
    for suffix in (".csv.gz", ".csv"):
        path = raw / f"{name}{suffix}"
        if path.exists():
            return path
    raise FileNotFoundError(f"{raw}/{name}.csv(.gz) bulunamadı; modül belgesine bak")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw/transfermarkt"))
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="public")
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    players = [p for p in store.read("players") if isinstance(p, Player)]
    teams = list({t.team_id: t for t in store.read("teams") if isinstance(t, Team)}.values())
    player_map = match_players(players, load_players(_find(args.raw, "players")))
    team_map = match_teams(teams, load_clubs(_find(args.raw, "clubs")))

    transfers = [
        t
        for t in load_transfers(_find(args.raw, "transfers"))
        if t.player_id in player_map or (t.from_team_id in team_map and t.to_team_id in team_map)
    ]
    transfers = remap_transfers(transfers, players=player_map, teams=team_map)
    values = [
        v.model_copy(
            update={
                "player_id": player_map[v.player_id],
                "team_id": team_map.get(v.team_id, v.team_id) if v.team_id else None,
            }
        )
        for v in load_valuations(_find(args.raw, "player_valuations"))
        if v.player_id in player_map
    ]
    store.write("transfers", "transfermarkt", transfers)
    store.write("market_values", "transfermarkt", values)
    store.write(
        "datasets",
        SOURCE,
        [
            DatasetRecord.of(
                OPEN_DATA_LICENSE,
                dataset_id=SOURCE,
                source=SOURCE,
                description="Transfermarkt transferleri ve piyasa değerleri",
            )
        ],
    )
    print(
        f"oyuncu eşlendi: {len(player_map)}/{len(players)}, kulüp: {len(team_map)}/{len(teams)}; "
        f"transfer: {len(transfers)}, değer: {len(values)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
