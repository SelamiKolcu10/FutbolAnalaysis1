"""Ligler arası benzer roller doğrulaması (Faz 5i, önceden konan kural).

Kullanım:
    uv run python -m nf_pipelines.validate_cross_league

Önce `build_profiles` (Parquet, en az iki lig) koşulmuş olmalı: `similar` ve
`similar_other_leagues` okunur. Mevkiler birleşik maçlardan (`PlayerSummary`, ince = karar,
kaba = bilgi); aday havuzu ≥ `--min-minutes` dk, kaleci hariç, ligi en çok dakika aldığı takımın
ligi. Çıktı: `<out>/cross_league.json` ve `<out>/cross_league.md`.
"""

import argparse
import json
import sys
from pathlib import Path

from nf_engines import PositionLevel
from nf_engines.common import PlayerSummary
from nf_pipelines.build_profiles import competition_ids
from nf_pipelines.result_stores import open_result_store
from nf_storage.canonical import CanonicalParquetStore
from nf_validation.cross_league import cross_league_verdicts, markdown_table, position_agreement


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--results", type=Path, default=Path("data/results"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--out", type=Path, default=Path("data/out/validation/faz5i"))
    parser.add_argument("--min-minutes", type=float, default=900.0)
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument("--tolerance", type=float, default=0.05)
    args = parser.parse_args(argv)

    results = open_result_store("parquet", results_root=args.results, tenant=args.tenant)
    league_rows = results.read("similar")
    other_rows = results.read("similar_other_leagues")
    if not league_rows or not other_rows:
        print("önce build_profiles koşun (en az iki lig): similar / similar_other_leagues boş")
        return 1
    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    matches = {c: store.read_all_match_data(c) for c in competition_ids(store, None)}
    league_of_team = {
        team: league
        for league, ms in matches.items()
        for md in ms
        for team in (md.match.home_team_id, md.match.away_team_id)
    }
    summary = PlayerSummary([md for ms in matches.values() for md in ms])
    league_of_player = {
        p: league_of_team[summary.team[p]]
        for p in summary.eligible(args.min_minutes, exclude_goalkeepers=True)
    }
    payload: dict[str, object] = {
        "leagues": sorted(matches),
        "top": args.top,
        "tolerance": args.tolerance,
        "candidates": len(league_of_player),
    }
    sections = []
    for level in (PositionLevel.FINE, PositionLevel.COARSE):
        positions = summary.positions(level)
        agreements = [
            *position_agreement(league_rows, positions, league_of_player, "league", args.top),
            *position_agreement(other_rows, positions, league_of_player, "other_leagues", args.top),
        ]
        verdicts = cross_league_verdicts(agreements, args.tolerance)
        payload[level.value] = {
            "agreements": [a.model_dump(mode="json") for a in agreements],
            "verdicts": [v.model_dump(mode="json") for v in verdicts],
        }
        role = "karar" if level is PositionLevel.FINE else "bilgi"
        sections.append(
            f"### Mevki: {level.value} ({role})\n\n{markdown_table(agreements, verdicts, args.top)}"
        )
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "cross_league.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    text = "\n\n".join(sections)
    (args.out / "cross_league.md").write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
