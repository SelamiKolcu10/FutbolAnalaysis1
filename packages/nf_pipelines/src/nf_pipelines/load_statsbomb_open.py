"""StatsBomb açık veri (olaylar, kadrolar, 360) → kanonik Parquet katmanı.

Kullanım:
    uv run python -m nf_adapters.statsbomb.download --competition 9 --season 281
    uv run python -m nf_pipelines.load_statsbomb_open --competition 9 --season 281

Bir yarışma-sezonun tüm maçlarını dönüştürür, possession/faz etiketler ve xT hesaplar
(nf_enrich), `<out>/<tenant>/` altına yazar. Varsayılan kiracı `statsbomb_open`: lisansı
(ticari ✗) `public` kiracısının sonuçlarına karışmaz. 360 karelerinin olay kimlikleri olay
dosyasıyla eşleşmeyen maçlar (sağlayıcı iki dosyayı ayrı sürümlemiş) karesiz yüklenir ve
raporlanır.

Kare kimliği (`nf_enrich.frame_identity`): varsayılan yalnız çapalar (aktör + kaleci). Çıkarılan
kimlikler yalnız `--infer-identity <varyant>` ile yazılır; Faz 6e kuralı geçmeden varsayılan
değişmez (docs/plans/2026-12-06-faz6e-360-kimlik.md).
"""

import argparse
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from nf_adapters.statsbomb.convert import (
    convert_match,
    to_competition,
    to_players,
    to_season,
    to_teams,
)
from nf_adapters.statsbomb.license import OPEN_DATA_LICENSE, SOURCE
from nf_adapters.statsbomb.raw import RawRecord, StatsBombOpenData
from nf_core import DatasetRecord, MatchData, Player, Team
from nf_enrich.frame_identity import IdentityVariant, identify_frames
from nf_enrich.phases import enrich_match
from nf_enrich.xt import apply_xt, fit_xt
from nf_storage.canonical import CanonicalParquetStore

DEFAULT_TENANT = "statsbomb_open"
# Bu oranın altında eşleşen kareler "uyumsuz sürüm" sayılır ve raporlanır
MIN_FRAME_COVERAGE = 0.99


@dataclass
class LoadSummary:
    part: str
    matches: int = 0
    appearances: int = 0
    actions: int = 0
    freeze_frames: int = 0
    identified_frame_rows: int = 0
    matches_with_frames: int = 0
    frame_mismatches: list[tuple[int, float]] = field(default_factory=list)
    failures: list[tuple[int, str]] = field(default_factory=list)
    xt_model_path: Path | None = None


def dataset_record(part: str, competition_id: str, season_id: str) -> DatasetRecord:
    """Yüklenen yarışma-sezon parçasının lisans etiketi."""
    return DatasetRecord.of(
        OPEN_DATA_LICENSE,
        dataset_id=f"{SOURCE}:{part}",
        source=SOURCE,
        description="StatsBomb açık olay verisi ve 360 donmuş kareleri",
        competition_id=competition_id,
        season_id=season_id,
    )


def frame_coverage(raw_events: Iterable[RawRecord], raw_frames: Iterable[RawRecord]) -> float:
    """360 karelerinin olay dosyasında karşılığı bulunan oranı (kare yoksa 1)."""
    ids = {e["id"] for e in raw_events}
    frames = [f["event_uuid"] for f in raw_frames]
    return sum(uid in ids for uid in frames) / len(frames) if frames else 1.0


def load_season(
    raw_root: Path,
    out_root: Path,
    competition: int,
    season: int,
    tenant_id: str = DEFAULT_TENANT,
    models_root: Path | None = None,
    identity_variant: IdentityVariant | None = None,
) -> LoadSummary:
    data = StatsBombOpenData(raw_root)
    raw_matches = data.matches(competition, season)
    if not raw_matches:
        raise ValueError(f"maç yok: yarışma {competition}, sezon {season}")
    comp, seas = to_competition(raw_matches[0]), to_season(raw_matches[0])
    part = f"{comp.competition_id}__{seas.season_id}"
    summary = LoadSummary(part=part)

    converted: list[MatchData] = []
    teams: dict[str, Team] = {}
    players: dict[str, Player] = {}
    for i, raw in enumerate(raw_matches, start=1):
        match_id = int(raw["match_id"])
        try:
            events, lineups, frames = (
                data.events(match_id),
                data.lineups(match_id),
                data.frames(match_id),
            )
            coverage = frame_coverage(events, frames)
            if coverage < MIN_FRAME_COVERAGE:
                summary.frame_mismatches.append((match_id, coverage))
            md = enrich_match(convert_match(raw, lineups, events, frames))
            converted.append(
                identify_frames(
                    md,
                    identity_variant or IdentityVariant.PRIOR,
                    infer=identity_variant is not None,
                )
            )
            teams.update((t.team_id, t) for t in to_teams(raw))
            players.update((p.player_id, p) for p in to_players(lineups))
        except Exception as exc:  # noqa: BLE001 — maç atlanır, özetle raporlanır
            summary.failures.append((match_id, f"{type(exc).__name__}: {exc}"))
        if i % 10 == 0:
            print(f"  {i}/{len(raw_matches)} maç dönüştürüldü", flush=True)

    xt_model = fit_xt((a for md in converted for a in md.actions), data_version=part)
    converted = [apply_xt(md, xt_model) for md in converted]
    if models_root is not None:
        model_dir = models_root / "xt" / tenant_id
        model_dir.mkdir(parents=True, exist_ok=True)
        summary.xt_model_path = model_dir / f"{part.replace(':', '_')}.json"
        summary.xt_model_path.write_text(xt_model.model_dump_json(), encoding="utf-8")

    store = CanonicalParquetStore(out_root, tenant_id=tenant_id)
    store.write("competitions", part, [comp])
    store.write("seasons", part, [seas])
    store.write("teams", part, [teams[k] for k in sorted(teams)])
    store.write("players", part, [players[k] for k in sorted(players)])
    store.write_match_data(part, converted)
    store.write("datasets", part, [dataset_record(part, comp.competition_id, seas.season_id)])

    summary.matches = len(converted)
    summary.appearances = sum(len(md.appearances) for md in converted)
    summary.actions = sum(len(md.actions) for md in converted)
    summary.freeze_frames = sum(len(md.freeze_frames) for md in converted)
    summary.matches_with_frames = sum(bool(md.freeze_frames) for md in converted)
    summary.identified_frame_rows = sum(
        f.player_id is not None for md in converted for f in md.freeze_frames
    )
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw/statsbomb"))
    parser.add_argument("--out", type=Path, default=Path("data/canonical"))
    parser.add_argument("--competition", type=int, default=9)
    parser.add_argument("--season", type=int, default=281)
    parser.add_argument("--tenant", default=DEFAULT_TENANT)
    parser.add_argument("--models", type=Path, default=Path("data/models"))
    parser.add_argument(
        "--infer-identity",
        choices=[v.value for v in IdentityVariant],
        default=None,
        help="kare kimliği çıkarım varyantı (verilmezse yalnız aktör/kaleci çapaları)",
    )
    args = parser.parse_args(argv)
    variant = IdentityVariant(args.infer_identity) if args.infer_identity else None

    print(f"yükleniyor: {args.competition}/{args.season} <- {args.raw}", flush=True)
    s = load_season(
        args.raw, args.out, args.competition, args.season, args.tenant, args.models, variant
    )
    print(
        f"parça={s.part} maç={s.matches} kadro={s.appearances} aksiyon={s.actions} "
        f"kare satırı={s.freeze_frames} (kareli maç {s.matches_with_frames}/{s.matches}, "
        f"kimlikli satır {s.identified_frame_rows})"
    )
    print(f"xT modeli: {s.xt_model_path}")
    for match_id, coverage in s.frame_mismatches:
        print(f"  UYARI maç {match_id}: 360 kareleri olaylarla eşleşmiyor (%{coverage * 100:.0f})")
    for match_id, error in s.failures:
        print(f"  ATLANDI maç {match_id}: {error}")
    return 1 if s.failures else 0


if __name__ == "__main__":
    sys.exit(main())
