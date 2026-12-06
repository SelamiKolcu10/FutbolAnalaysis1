"""Benzerlik yöntemlerinin kendi kendini bulma testi (Faz 2 çıkış koşulu).

Kullanım:
    uv run python -m nf_pipelines.validate_similarity --competition wyscout:364
        --competition wyscout:426 --competition wyscout:795 --out data/out/validation/pooled

`--competition` tekrarlanabilir: birden çok lig tek havuzda (ligler arası benzerlik) sınanır;
sezon maç saatine göre ikiye bölünür.

Çıktı: `<out>/self_retrieval.json` (sıralar dahil) ve `<out>/self_retrieval.md` (tablolar).
Çıkış koşulu: hiçbir faz grubunda SimRank − taban MRR farkının %95 aralığı 0'ın altında değil.
"""

import argparse
import json
import sys
from pathlib import Path

from nf_engines import PhaseGroup
from nf_engines.similarity import methods
from nf_pipelines.build_profiles import competition_ids
from nf_storage.canonical import CanonicalParquetStore
from nf_validation.self_retrieval import (
    compare,
    comparison_table,
    league_diagnostic_table,
    markdown_table,
    self_retrieval,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--competition", action="append", dest="competitions")
    parser.add_argument("--out", type=Path, default=Path("data/out/validation"))
    parser.add_argument("--min-minutes", type=float, default=900.0)
    parser.add_argument("--methods", nargs="*", default=methods.names())
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    leagues = competition_ids(store, args.competitions or ["wyscout:364"])
    league = [md for c in leagues for md in store.read_all_match_data(c)]
    league_of_team = {
        team: md.match.competition_id
        for md in league
        for team in (md.match.home_team_id, md.match.away_team_id)
    }
    scores = self_retrieval(
        league,
        args.methods,
        list(PhaseGroup),
        min_minutes=args.min_minutes,
        # havuz N kat büyür: lig içi ilk 10'un karşılığı yaklaşık ilk 10·N
        ks=sorted({1, 5, 10, 10 * len(leagues)}),
        league_of_team=league_of_team if len(leagues) > 1 else None,
    )
    baselines = [m for m in ("stats_vector", "netmf") if m in args.methods]
    comparisons = compare(scores, "simrank", baselines) if "simrank" in args.methods else []
    args.out.mkdir(parents=True, exist_ok=True)
    payload = {
        "competition": ", ".join(leagues),
        "matches": len(league),
        "min_minutes": args.min_minutes,
        "scores": [s.model_dump(mode="json") for s in scores],
        "comparisons": [c.model_dump(mode="json") for c in comparisons],
        "exit_criterion_met": bool(comparisons) and all(c.verdict != "worse" for c in comparisons),
    }
    (args.out / "self_retrieval.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    met = payload["exit_criterion_met"]
    table = "\n\n".join(
        [
            markdown_table(scores),
            *filter(None, [league_diagnostic_table(scores)]),
            comparison_table(comparisons),
            f"Çıkış koşulu (SimRank ≥ tabanlar): {met}",
        ]
    )
    (args.out / "self_retrieval.md").write_text(table + "\n", encoding="utf-8")
    print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
