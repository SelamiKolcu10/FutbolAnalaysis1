"""Faz 3 doğrulaması: simülasyon ve gerçek yokluk korelasyonu ve teknik direktör yedeği Hit@k.

Kullanım:
    uv run python -m nf_pipelines.validate_irreplaceability --competition wyscout:364

Çıktı: `<out>/<lig>/irreplaceability.json`, `<out>/<lig>/irreplaceability.md` ve deney kaydına
(`data/experiments/<kiracı>/runs.jsonl`) bir satır.
"""

import argparse
import json
import sys
from pathlib import Path

from nf_engines import PhaseGroup
from nf_engines.common import data_version_of
from nf_engines.irreplaceability import (
    TEAM_METRICS,
    IrreplaceabilityRequest,
    irreplaceability,
)
from nf_engines.irreplaceability.engine import VERSION as IRR_VERSION
from nf_storage.canonical import CanonicalParquetStore
from nf_storage.experiments import ExperimentLog
from nf_validation.irreplaceability_check import correlate, correlation_table
from nf_validation.manager_replacement import manager_replacement, replacement_table


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--competition", default="wyscout:364")
    parser.add_argument("--out", type=Path, default=Path("data/out/validation"))
    parser.add_argument("--experiments", type=Path, default=Path("data/experiments"))
    parser.add_argument("--min-minutes", type=float, default=900.0)
    parser.add_argument("--min-share", type=float, default=0.5)
    args = parser.parse_args(argv)

    league = CanonicalParquetStore(args.canonical, tenant_id=args.tenant).read_all_match_data(
        args.competition
    )
    teams = sorted({t for md in league for t in (md.match.home_team_id, md.match.away_team_id)})
    phase = PhaseGroup.IN_POSSESSION
    results = [
        irreplaceability(
            league,
            IrreplaceabilityRequest(
                team_id=t, phase_group=phase, min_minutes=args.min_minutes, min_share=args.min_share
            ),
        )
        for t in teams
    ]
    reports = [correlate(results, m) for m in TEAM_METRICS]
    replacement = manager_replacement(
        league, phase_group=phase, min_minutes=args.min_minutes, min_share=args.min_share
    )

    out = args.out / args.competition.replace(":", "_")
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "competition": args.competition,
        "matches": len(league),
        "correlations": [r.model_dump(mode="json") for r in reports],
        "manager_replacement": [s.model_dump(mode="json") for s in replacement],
        "teams": [r.model_dump(mode="json") for r in results],
    }
    (out / "irreplaceability.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    text = "\n\n".join(
        [
            f"## {args.competition} — simülasyon ve gerçek yokluk ({phase.value})",
            correlation_table(reports),
            "## Teknik direktör yedeği",
            replacement_table(replacement),
        ]
    )
    (out / "irreplaceability.md").write_text(text + "\n", encoding="utf-8")
    print(text)

    ExperimentLog(args.experiments, tenant_id=args.tenant).log(
        "irreplaceability_validation",
        data_version=data_version_of(league),
        versions={"irreplaceability": IRR_VERSION},
        params={
            "competition": args.competition,
            "phase_group": phase.value,
            "min_minutes": args.min_minutes,
            "min_share": args.min_share,
        },
        metrics={
            **{f"spearman_{r.metric}": r.spearman for r in reports},
            **{f"replacement_mrr_{s.method}": s.mrr for s in replacement},
            **{f"replacement_hit1_{s.method}": s.hit_at[1] for s in replacement},
        },
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
