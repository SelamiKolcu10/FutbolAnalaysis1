"""Benzerlik yöntemlerinin kendi kendini bulma testi (Faz 2 çıkış koşulu).

Kullanım:
    uv run python -m nf_pipelines.validate_similarity --competition wyscout:364

Çıktı: `<out>/self_retrieval.json` (sıralar dahil) ve `<out>/self_retrieval.md` (tablo).
"""

import argparse
import json
import sys
from pathlib import Path

from nf_engines import PhaseGroup
from nf_engines.similarity import methods
from nf_storage.canonical import CanonicalParquetStore
from nf_validation.self_retrieval import markdown_table, self_retrieval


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
    args.out.mkdir(parents=True, exist_ok=True)
    payload = {
        "competition": args.competition,
        "matches": len(league),
        "min_minutes": args.min_minutes,
        "scores": [s.model_dump(mode="json") for s in scores],
    }
    (args.out / "self_retrieval.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    table = markdown_table(scores)
    (args.out / "self_retrieval.md").write_text(table + "\n", encoding="utf-8")
    print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
