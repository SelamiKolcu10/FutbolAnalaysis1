"""Wyscout açık veri → kanonik Parquet katmanı.

Kullanım:
    uv run python -m nf_pipelines.load_wyscout_open --area England

Bir bölgenin (lig/turnuva) tüm maçlarını dönüştürür, possession/faz etiketler ve xT
hesaplar (nf_enrich), `<out>/<tenant>/` altına yazar; xT modeli `<models>/xt/` altına.
Dönüştürülemeyen maçlar atlanır ve özetle birlikte raporlanır.
"""

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path

from nf_adapters.wyscout.convert import (
    convert_match,
    parse_kickoff,
    to_competition,
    to_player,
    to_season,
    to_team,
)
from nf_adapters.wyscout.ids import wyscout_id
from nf_adapters.wyscout.license import OPEN_DATA_LICENSE, SOURCE
from nf_adapters.wyscout.raw import WyscoutOpenData
from nf_core import DatasetRecord, MatchData
from nf_enrich.phases import enrich_match
from nf_enrich.xt import apply_xt, fit_xt
from nf_storage.canonical import CanonicalParquetStore


@dataclass
class LoadSummary:
    part: str
    matches: int = 0
    appearances: int = 0
    actions: int = 0
    failures: list[tuple[int, str]] = field(default_factory=list)
    xt_model_path: Path | None = None


def dataset_record(part: str, competition_id: str, season_id: str) -> DatasetRecord:
    """Yüklenen lig-sezon parçasının lisans etiketi."""
    return DatasetRecord.of(
        OPEN_DATA_LICENSE,
        dataset_id=f"{SOURCE}:{part}",
        source=SOURCE,
        description="Wyscout açık olay verisi",
        competition_id=competition_id,
        season_id=season_id,
    )


def load_area(
    raw_root: Path,
    out_root: Path,
    area: str,
    tenant_id: str = "public",
    models_root: Path | None = None,
) -> LoadSummary:
    data = WyscoutOpenData(raw_root)
    raw_matches = data.matches(area)
    if not raw_matches:
        raise ValueError(f"bölgede maç yok: {area}")
    events = data.events_by_match(area)
    roles = data.roles()

    comp_raw_id = int(raw_matches[0]["competitionId"])
    season_raw_id = int(raw_matches[0]["seasonId"])
    season = to_season(season_raw_id, comp_raw_id, (parse_kickoff(m) for m in raw_matches))
    competition = next(
        to_competition(c) for c in data.competitions() if int(c["wyId"]) == comp_raw_id
    )
    part = f"{competition.competition_id}__{season.season_id}"
    summary = LoadSummary(part=part)

    converted: list[MatchData] = []
    for i, raw in enumerate(raw_matches, start=1):
        match_id = int(raw["wyId"])
        try:
            md = convert_match(raw, events.get(match_id, []), roles)
            converted.append(enrich_match(md))
        except Exception as exc:  # noqa: BLE001 — maç atlanır, özetle raporlanır
            summary.failures.append((match_id, f"{type(exc).__name__}: {exc}"))
        if i % 50 == 0:
            print(f"  {i}/{len(raw_matches)} maç dönüştürüldü", flush=True)

    # xT sezonun tamamında fit edilip uygulanır (geriye dönük testte tarih kesmeli fit gerekir)
    xt_model = fit_xt((a for md in converted for a in md.actions), data_version=part)
    converted = [apply_xt(md, xt_model) for md in converted]
    if models_root is not None:
        model_dir = models_root / "xt" / tenant_id
        model_dir.mkdir(parents=True, exist_ok=True)
        summary.xt_model_path = model_dir / f"{part.replace(':', '_')}.json"
        summary.xt_model_path.write_text(xt_model.model_dump_json(), encoding="utf-8")

    team_ids = {t for md in converted for t in (md.match.home_team_id, md.match.away_team_id)}
    player_ids = {a.player_id for md in converted for a in md.appearances}
    teams = [to_team(t) for t in data.teams() if wyscout_id(t["wyId"]) in team_ids]
    players = [to_player(p) for p in data.players() if wyscout_id(p["wyId"]) in player_ids]

    store = CanonicalParquetStore(out_root, tenant_id=tenant_id)
    store.write("competitions", part, [competition])
    store.write("seasons", part, [season])
    store.write("teams", part, teams)
    store.write("players", part, players)
    store.write_match_data(part, converted)
    store.write(
        "datasets", part, [dataset_record(part, competition.competition_id, season.season_id)]
    )

    summary.matches = len(converted)
    summary.appearances = sum(len(md.appearances) for md in converted)
    summary.actions = sum(len(md.actions) for md in converted)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw/wyscout"))
    parser.add_argument("--out", type=Path, default=Path("data/canonical"))
    parser.add_argument("--area", default="England")
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--models", type=Path, default=Path("data/models"))
    args = parser.parse_args(argv)

    print(f"yükleniyor: {args.area} <- {args.raw}", flush=True)
    s = load_area(args.raw, args.out, args.area, args.tenant, args.models)
    print(f"parça={s.part} maç={s.matches} kadro={s.appearances} aksiyon={s.actions}")
    print(f"xT modeli: {s.xt_model_path}")
    for match_id, error in s.failures:
        print(f"  ATLANDI maç {match_id}: {error}")
    return 1 if s.failures else 0


if __name__ == "__main__":
    sys.exit(main())
