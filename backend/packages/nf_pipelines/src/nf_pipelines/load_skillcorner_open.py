"""SkillCorner açık verisi (maç üst verisi + takip) → kanonik Parquet katmanı.

Kullanım:
    uv run python -m nf_adapters.skillcorner.download
    uv run python -m nf_pipelines.load_skillcorner_open [--fps 1]

Maçlar tek tek dönüştürülür ve maç başına parça olarak yazılır (takip verisi büyük; bellek
korunur). Takımlar, oyuncular, yarışma ve sezon tüm maçlardan toplanıp bir kez yazılır. Kiracı
`skillcorner_open`, lisans MIT (atıf). Olay verisi yok: yetenekler `lineups` + `tracking`.
"""

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path

from nf_adapters.skillcorner.convert import (
    convert_match,
    to_competition,
    to_players,
    to_season,
    to_teams,
)
from nf_adapters.skillcorner.license import OPEN_DATA_LICENSE, SOURCE
from nf_adapters.skillcorner.raw import SkillCornerOpenData
from nf_core import Competition, DatasetRecord, Player, Season, Team
from nf_storage.canonical import CanonicalParquetStore

DEFAULT_TENANT = "skillcorner_open"


@dataclass
class LoadSummary:
    matches: int = 0
    appearances: int = 0
    tracking_rows: int = 0
    parts: list[str] = field(default_factory=list)
    failures: list[tuple[int, str]] = field(default_factory=list)


def dataset_record(part: str, competition_id: str, season_id: str) -> DatasetRecord:
    return DatasetRecord.of(
        OPEN_DATA_LICENSE,
        dataset_id=f"{SOURCE}:{part}",
        source=SOURCE,
        description="SkillCorner açık yayın görüntüsü takip verisi (A-League 2024/25 örneği)",
        competition_id=competition_id,
        season_id=season_id,
    )


def load(
    raw_root: Path,
    out_root: Path,
    *,
    tenant_id: str = DEFAULT_TENANT,
    fps: int = 1,
    match_ids: list[int] | None = None,
) -> LoadSummary:
    data = SkillCornerOpenData(raw_root)
    ids = match_ids or [int(m["id"]) for m in data.matches()]
    store = CanonicalParquetStore(out_root, tenant_id=tenant_id)
    summary = LoadSummary()
    competitions: dict[str, Competition] = {}
    seasons: dict[str, Season] = {}
    teams: dict[str, Team] = {}
    players: dict[str, Player] = {}
    for i, match_id in enumerate(ids, start=1):
        try:
            meta = data.meta(match_id)
            md = convert_match(meta, data.tracking(match_id), fps=fps)
        except Exception as exc:  # noqa: BLE001 — maç atlanır, özetle raporlanır
            summary.failures.append((match_id, f"{type(exc).__name__}: {exc}"))
            continue
        comp, seas = to_competition(meta), to_season(meta)
        competitions[comp.competition_id] = comp
        seasons[seas.season_id] = seas
        teams.update((t.team_id, t) for t in to_teams(meta))
        players.update((p.player_id, p) for p in to_players(meta))
        part = f"{comp.competition_id}__{seas.season_id}__{md.match.match_id}"
        store.write_match_data(part, [md])
        summary.parts.append(part)
        summary.matches += 1
        summary.appearances += len(md.appearances)
        summary.tracking_rows += len(md.tracking)
        print(f"  {i}/{len(ids)} maç {match_id}: {len(md.tracking)} takip satırı", flush=True)

    for comp in competitions.values():
        for seas in seasons.values():
            if seas.competition_id != comp.competition_id:
                continue
            part = f"{comp.competition_id}__{seas.season_id}"
            store.write("competitions", part, [comp])
            store.write("seasons", part, [seas])
            store.write(
                "datasets", part, [dataset_record(part, comp.competition_id, seas.season_id)]
            )
    if competitions:
        common = "__".join(sorted(competitions))
        store.write("teams", common, [teams[k] for k in sorted(teams)])
        store.write("players", common, [players[k] for k in sorted(players)])
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw/skillcorner"))
    parser.add_argument("--out", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default=DEFAULT_TENANT)
    parser.add_argument("--fps", type=int, default=1, choices=(1, 2, 5, 10))
    parser.add_argument("--match", type=int, action="append", dest="matches")
    args = parser.parse_args(argv)

    s = load(args.raw, args.out, tenant_id=args.tenant, fps=args.fps, match_ids=args.matches)
    print(f"maç={s.matches} kadro={s.appearances} takip satırı={s.tracking_rows} ({args.fps} fps)")
    for match_id, error in s.failures:
        print(f"  ATLANDI maç {match_id}: {error}")
    return 1 if s.failures else 0


if __name__ == "__main__":
    sys.exit(main())
