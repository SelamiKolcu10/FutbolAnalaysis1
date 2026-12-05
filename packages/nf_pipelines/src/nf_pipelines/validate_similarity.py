"""Benzerlik yöntemlerinin kendi kendini bulma testi (Faz 2 çıkış koşulu).

Kullanım:
    uv run python -m nf_pipelines.validate_similarity --competition wyscout:364

Çıktı: `<out>/self_retrieval.json` (sıralar dahil) ve `<out>/self_retrieval.md` (tablolar).
Çıkış koşulu: hiçbir faz grubunda SimRank − taban MRR farkının %95 aralığı 0'ın altında değil.
"""

import argparse
import json
import sys
from pathlib import Path

from nf_engines import PhaseGroup
from nf_engines.similarity import methods
from nf_storage.canonical import CanonicalParquetStore
from nf_validation.self_retrieval import compare, comparison_table, markdown_table, self_retrieval


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--competition", default="wyscout:364")
    parser.add_argument("--out", type=Path, default=Path("data/out/validation"))
    parser.add_argument("--min-minutes", type=float, default=900.0)
    parser.add_argument("--methods", nargs="*", default=methods.names())
    args = parser.parse_args(argv)

    league = CanonicalParquetStore(args.canonical, tenant_id=args.tenant).read_all_match_data(
        args.competition
    )
    scores = self_retrieval(league, args.methods, list(PhaseGroup), min_minutes=args.min_minutes)
    baselines = [m for m in ("stats_vector", "netmf") if m in args.methods]
    comparisons = compare(scores, "simrank", baselines) if "simrank" in args.methods else []
    args.out.mkdir(parents=True, exist_ok=True)
    payload = {
        "competition": args.competition,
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
            comparison_table(comparisons),
            f"Çıkış koşulu (SimRank ≥ tabanlar): {met}",
        ]
    )
    (args.out / "self_retrieval.md").write_text(table + "\n", encoding="utf-8")
    print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
