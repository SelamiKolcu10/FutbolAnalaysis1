"""MarkingBipartite doğrulaması (Faz 6j, önceden konan akla yatkınlık kuralı).

Kullanım:
    uv run python -m nf_pipelines.validate_marking

Maçlar tek tek okunur (takip verisi büyük). Her maçta iki takım için tutma çiftleri çıkarılır;
tüm konumlarla ve yalnız algılanan konumlarla (duyarlılık). Çıktı: `<out>/marking.json`, `.md`;
deney kaydı.
"""

import argparse
import json
import sys
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from nf_core import MatchData
from nf_engines.common import data_version_of
from nf_graph.builders.marking import RADIUS_M, VERSION, Mark, handovers, marking_assignments
from nf_pipelines.names import load_names
from nf_storage.canonical import CanonicalParquetStore
from nf_storage.experiments import ExperimentLog
from nf_validation.marking import persistence, plausibility, position_shares


def _marks(md: MatchData, *, detected_only: bool) -> list[Mark]:
    return [
        m
        for team in (md.match.home_team_id, md.match.away_team_id)
        for m in marking_assignments(md, team, detected_only=detected_only)
    ]


def evaluate(matches: Iterable[MatchData], names: dict[str, str] | None = None) -> dict[str, Any]:
    names = names or {}
    result: dict[str, Any] = {"matches": 0}
    collected: dict[bool, list[Mark]] = {False: [], True: []}
    position: dict[str, str | None] = {}
    giving: Counter[str] = Counter()
    for md in matches:
        result["matches"] += 1
        position.update({p.player_id: p.position for p in md.appearances})
        for detected_only in (False, True):
            marks = _marks(md, detected_only=detected_only)
            collected[detected_only] += marks
            if not detected_only:
                giving.update(giver for giver, _, _ in handovers(marks))
    for detected_only, marks in collected.items():
        shares = position_shares(marks, position)
        same, base = persistence(marks)
        key = "detected_only" if detected_only else "all"
        result[key] = {
            "marks": len(marks),
            "shares": {d: {a: round(v, 3) for a, v in row.items()} for d, row in shares.items()},
            "rule": plausibility(shares),
            "persistence": round(same, 3),
            "persistence_baseline": round(base, 3),
        }
    pairs = Counter((m.defender, m.attacker) for m in collected[False])
    result["top_pairs"] = [
        {"defender": names.get(d, d), "attacker": names.get(a, a), "frames": n}
        for (d, a), n in pairs.most_common(10)
    ]
    result["top_handovers"] = [
        {"player": names.get(p, p), "handovers_out": n} for p, n in giving.most_common(5)
    ]
    result["passed"] = bool(result["all"]["rule"]["passed"])
    return result


def markdown(r: dict[str, Any]) -> str:
    lines = [f"Maç: {r['matches']}", ""]
    for key in ("all", "detected_only"):
        part = r[key]
        rule = part["rule"]
        lines += [
            f"### {key} — {part['marks']} tutma karesi",
            "",
            "| savunan → hücumcu | " + " | ".join(("DF", "MD", "FW")) + " |",
            "|---|---|---|---|",
        ]
        for d in ("DF", "MD", "FW"):
            row = part["shares"].get(d, {})
            lines.append(
                f"| {d} | " + " | ".join(f"{row.get(a, 0):.2f}" for a in ("DF", "MD", "FW")) + " |"
            )
        lines += [
            "",
            f"DF en çok → {rule['df_top']}, FW en çok → {rule['fw_top']}, "
            f"pay(DF→FW)/pay(DF→DF) = {rule['df_fw_over_df']:.2f} → "
            f"**{'GEÇTİ' if rule['passed'] else 'GEÇMEDİ'}** · kalıcılık {part['persistence']:.2f} "
            f"(taban {part['persistence_baseline']:.2f})",
            "",
        ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="skillcorner_open")
    parser.add_argument("--experiments", type=Path, default=Path("data/experiments"))
    parser.add_argument("--out", type=Path, default=Path("data/out/validation/faz6j"))
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    overview = store.read_all_match_data()  # takipsiz: yalnız kimlikler ve veri sürümü
    ids = [md.match.match_id for md in overview]
    if not ids:
        print(f"'{args.tenant}' kiracısında maç yok; önce load_skillcorner_open koşun")
        return 1
    _, names, _ = load_names(store)
    result = evaluate((store.read_match_data(i) for i in ids), names)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "marking.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    table = markdown(result)
    (args.out / "marking.md").write_text(table + "\n", encoding="utf-8")
    ExperimentLog(args.experiments, tenant_id=args.tenant).log(
        "marking",
        data_version=data_version_of(overview),
        versions={"marking": VERSION},
        params={"radius_m": RADIUS_M},
        metrics={k: result[k] for k in ("all", "detected_only", "passed")},
    )
    print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
