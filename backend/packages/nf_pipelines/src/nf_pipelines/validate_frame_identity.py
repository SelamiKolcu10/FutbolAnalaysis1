"""360 kare kimliği doğrulaması (Faz 6e, önceden konan kural).

Kullanım:
    uv run python -m nf_pipelines.validate_frame_identity

Karesi olan maçlar tarihe göre sıralanır: ilk yarı geliştirme (varyant seçimi, birincil doğruluk),
ikinci yarı sınama (rapor). Kural: seçilen varyantın sınama birincil doğruluğu ≥ `--threshold` ve
≥ `--baseline-multiple` × rastgele taban. Çıktı: `<out>/frame_identity.json`, `.md`; deney kaydı.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from nf_core import MatchData
from nf_engines.common import data_version_of
from nf_enrich.frame_identity import VERSION, IdentityVariant, expanded_minutes, identify_frames
from nf_storage.canonical import CanonicalParquetStore
from nf_storage.experiments import ExperimentLog
from nf_validation.frame_identity import IdentityScore, actor_labels, offball_labels, score

THRESHOLD = 0.70
BASELINE_MULTIPLE = 3.0


def _scores(
    matches: Sequence[MatchData], variant: IdentityVariant
) -> tuple[IdentityScore, IdentityScore]:
    """(birincil: top dışı sözde etiket, ikincil: aktör gizleme)."""
    primary, secondary = IdentityScore(), IdentityScore()
    for md in matches:
        minutes = expanded_minutes(md.actions)
        primary += score(identify_frames(md, variant), offball_labels(md), minutes)
        hidden = identify_frames(md, variant, anchor_actor=False)
        secondary += score(hidden, actor_labels(md), minutes, actor_anchored=False)
    return primary, secondary


def _row(s: IdentityScore) -> dict[str, Any]:
    return {
        "n": s.n,
        "accuracy": round(s.accuracy, 4),
        "random_baseline": round(s.random_baseline, 4),
        "unknown": s.unknown,
    }


def evaluate(
    matches: Sequence[MatchData],
    *,
    threshold: float = THRESHOLD,
    baseline_multiple: float = BASELINE_MULTIPLE,
) -> dict[str, Any]:
    framed = sorted(
        (md for md in matches if md.freeze_frames),
        key=lambda md: (md.match.kickoff or datetime.min, md.match.match_id),
    )
    half = len(framed) // 2
    splits = {"dev": framed[:half], "test": framed[half:]}
    table: dict[str, dict[str, dict[str, Any]]] = {}
    dev_primary: dict[IdentityVariant, float] = {}
    test_primary: dict[IdentityVariant, IdentityScore] = {}
    for variant in IdentityVariant:
        table[variant.value] = {}
        for split, ms in splits.items():
            primary, secondary = _scores(ms, variant)
            table[variant.value][f"{split}_primary"] = _row(primary)
            table[variant.value][f"{split}_actor_hidden"] = _row(secondary)
            if split == "dev":
                dev_primary[variant] = primary.accuracy
            else:
                test_primary[variant] = primary
    # eşitlikte daha basit varyant (tanım sırası: prior önce)
    chosen = max(IdentityVariant, key=lambda v: dev_primary[v])
    test = test_primary[chosen]
    passed = (
        test.accuracy >= threshold and test.accuracy >= baseline_multiple * test.random_baseline
    )
    return {
        "matches": {k: [md.match.match_id for md in v] for k, v in splits.items()},
        "threshold": threshold,
        "baseline_multiple": baseline_multiple,
        "variants": table,
        "chosen": chosen.value,
        "test_accuracy": round(test.accuracy, 4),
        "test_random_baseline": round(test.random_baseline, 4),
        "passed": passed,
    }


def markdown(result: dict[str, Any]) -> str:
    lines = [
        "| varyant | bölüm | birincil doğruluk (n) | taban | aktör gizli doğruluk (n) |",
        "|---|---|---|---|---|",
    ]
    for variant, parts in result["variants"].items():
        for split in ("dev", "test"):
            p, s = parts[f"{split}_primary"], parts[f"{split}_actor_hidden"]
            lines.append(
                f"| {variant} | {split} | {p['accuracy']:.3f} ({p['n']}) | "
                f"{p['random_baseline']:.3f} | {s['accuracy']:.3f} ({s['n']}) |"
            )
    verdict = "GEÇTİ" if result["passed"] else "GEÇMEDİ"
    lines.append("")
    lines.append(
        f"Seçilen: `{result['chosen']}` · sınama {result['test_accuracy']:.3f} "
        f"(eşik {result['threshold']}, taban × {result['baseline_multiple']} = "
        f"{result['baseline_multiple'] * result['test_random_baseline']:.3f}) → **{verdict}**"
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="statsbomb_open")
    parser.add_argument("--experiments", type=Path, default=Path("data/experiments"))
    parser.add_argument("--out", type=Path, default=Path("data/out/validation/faz6e"))
    parser.add_argument("--threshold", type=float, default=THRESHOLD)
    parser.add_argument("--baseline-multiple", type=float, default=BASELINE_MULTIPLE)
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    matches = list(store.read_all_match_data())
    if not any(md.freeze_frames for md in matches):
        print(f"'{args.tenant}' kiracısında donmuş kare yok; önce load_statsbomb_open koşun")
        return 1
    result = evaluate(matches, threshold=args.threshold, baseline_multiple=args.baseline_multiple)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "frame_identity.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    table = markdown(result)
    (args.out / "frame_identity.md").write_text(table + "\n", encoding="utf-8")
    ExperimentLog(args.experiments, tenant_id=args.tenant).log(
        "frame_identity",
        data_version=data_version_of([md for md in matches if md.freeze_frames]),
        versions={"frame_identity": VERSION},
        params={"threshold": args.threshold, "baseline_multiple": args.baseline_multiple},
        metrics={
            k: result[k] for k in ("chosen", "test_accuracy", "test_random_baseline", "passed")
        }
        | {"variants": result["variants"]},
    )
    print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
