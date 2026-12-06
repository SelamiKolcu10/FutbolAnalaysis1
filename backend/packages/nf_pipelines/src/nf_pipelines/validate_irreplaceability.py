"""Faz 3 doğrulaması: simülasyon ve gerçek yokluk korelasyonu ve teknik direktör yedeği Hit@k.

Kullanım:
    uv run python -m nf_pipelines.validate_irreplaceability --competition wyscout:364
    # savunma vazgeçilmezliği (Faz 6g), üç lig + birleşik, yedek analizi olmadan:
    uv run python -m nf_pipelines.validate_irreplaceability --network defensive_chain \
        --phase-group out_of_possession --competition all --skip-replacement

Çıktı: `<out>/<lig>/<ad>.json`, `.md` (ad: `irreplaceability`, pas ağı dışında
`irreplaceability_<ağ>_<faz>`); birden çok ligde `<out>/pooled/` birleşik korelasyon. Deney kaydına
(`data/experiments/<kiracı>/runs.jsonl`) bir satır.
"""

import argparse
import hashlib
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, get_args

from nf_engines import PhaseGroup
from nf_engines.common import data_version_of
from nf_engines.irreplaceability import (
    TEAM_METRICS,
    IrreplaceabilityRequest,
    IrreplaceabilityResult,
    irreplaceability,
)
from nf_engines.irreplaceability.engine import VERSION as IRR_VERSION
from nf_engines.irreplaceability.engine import Network
from nf_pipelines.build_profiles import competition_ids
from nf_storage.canonical import CanonicalParquetStore
from nf_storage.experiments import ExperimentLog
from nf_validation.irreplaceability_check import (
    CorrelationReport,
    correlate,
    correlation_table,
)
from nf_validation.manager_replacement import manager_replacement, replacement_table


def output_name(network: str, phase: PhaseGroup) -> str:
    if network == "pass_network" and phase is PhaseGroup.IN_POSSESSION:
        return "irreplaceability"  # Faz 3 dosya adı korunur
    return f"irreplaceability_{network}_{phase.value}"


def pooled_reports(
    results: Mapping[str, Sequence[IrreplaceabilityResult]],
) -> list[CorrelationReport]:
    """Tüm liglerin oyuncuları tek örneklemde (Faz 3 "üçü birlikte" satırı)."""
    everything = [r for rs in results.values() for r in rs]
    return [correlate(everything, m) for m in TEAM_METRICS]


def load_saved_results(
    out_root: Path, leagues: Sequence[str], name: str
) -> dict[str, list[IrreplaceabilityResult]]:
    """Daha önce lig lig yazılmış sonuçlar (bellek dar olduğunda ligler ayrı koşulur)."""
    loaded: dict[str, list[IrreplaceabilityResult]] = {}
    for competition in leagues:
        path = out_root / competition.replace(":", "_") / f"{name}.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        loaded[competition] = [IrreplaceabilityResult.model_validate(t) for t in payload["teams"]]
    return loaded


def _files_version(results: Mapping[str, Sequence[IrreplaceabilityResult]]) -> str:
    """Kayıtlı sonuçlardan birleşimde veri sürümü: takım sonuçlarının sürümlerinin özeti."""
    versions = sorted({r.provenance.data_version for rs in results.values() for r in rs})
    digest = hashlib.sha256("|".join(versions).encode("utf-8")).hexdigest()[:12]
    return f"files:{len(versions)}:{digest}"


def _write(out: Path, name: str, payload: dict[str, Any], text: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / f"{name}.md").write_text(text + "\n", encoding="utf-8")
    print(text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument(
        "--competition", nargs="+", default=["wyscout:364"], help="lig kimlikleri veya 'all'"
    )
    parser.add_argument("--network", choices=get_args(Network), default="pass_network")
    parser.add_argument(
        "--phase-group", choices=[g.value for g in PhaseGroup], default="in_possession"
    )
    parser.add_argument("--skip-replacement", action="store_true")
    parser.add_argument(
        "--pool-from-files",
        action="store_true",
        help="ligleri yeniden koşmadan, kayıtlı lig sonuçlarından birleşik korelasyon",
    )
    parser.add_argument("--out", type=Path, default=Path("data/out/validation"))
    parser.add_argument("--experiments", type=Path, default=Path("data/experiments"))
    parser.add_argument("--min-minutes", type=float, default=900.0)
    parser.add_argument("--min-share", type=float, default=0.5)
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    leagues = (
        competition_ids(store, None) if args.competition == ["all"] else list(args.competition)
    )
    phase = PhaseGroup(args.phase_group)
    network: Network = args.network
    name = output_name(network, phase)
    all_results: dict[str, list[IrreplaceabilityResult]] = {}
    all_matches = []
    metrics: dict[str, float | None] = {}
    if args.pool_from_files:
        all_results = load_saved_results(args.out, leagues, name)
        leagues_to_run: list[str] = []
    else:
        leagues_to_run = leagues
    for competition in leagues_to_run:
        league = store.read_all_match_data(competition)
        all_matches += league
        teams = sorted({t for md in league for t in (md.match.home_team_id, md.match.away_team_id)})
        results = [
            irreplaceability(
                league,
                IrreplaceabilityRequest(
                    team_id=t,
                    network=network,
                    phase_group=phase,
                    min_minutes=args.min_minutes,
                    min_share=args.min_share,
                ),
            )
            for t in teams
        ]
        all_results[competition] = results
        reports = [correlate(results, m) for m in TEAM_METRICS]
        replacement = (
            []
            if args.skip_replacement
            else manager_replacement(
                league, phase_group=phase, min_minutes=args.min_minutes, min_share=args.min_share
            )
        )
        sections = [
            f"## {competition} — simülasyon ve gerçek yokluk ({network}, {phase.value})",
            correlation_table(reports),
        ]
        if replacement:
            sections += ["## Teknik direktör yedeği", replacement_table(replacement)]
        _write(
            args.out / competition.replace(":", "_"),
            name,
            {
                "competition": competition,
                "network": network,
                "phase_group": phase.value,
                "matches": len(league),
                "correlations": [r.model_dump(mode="json") for r in reports],
                "manager_replacement": [s.model_dump(mode="json") for s in replacement],
                "teams": [r.model_dump(mode="json") for r in results],
            },
            "\n\n".join(sections),
        )
        key = competition.replace(":", "_")
        metrics |= {f"{key}_spearman_{r.metric}": r.spearman for r in reports}
        metrics |= {f"{key}_replacement_mrr_{s.method}": s.mrr for s in replacement}

    if len(leagues) > 1:
        pooled = pooled_reports(all_results)
        _write(
            args.out / "pooled",
            name,
            {
                "competitions": leagues,
                "network": network,
                "phase_group": phase.value,
                "correlations": [r.model_dump(mode="json") for r in pooled],
            },
            f"## Birleşik ({', '.join(leagues)}) — {network}, {phase.value}\n\n"
            + correlation_table(pooled),
        )
        for r in pooled:
            metrics |= {
                f"pooled_spearman_{r.metric}": r.spearman,
                f"pooled_ci_low_{r.metric}": r.ci_low,
                f"pooled_ci_high_{r.metric}": r.ci_high,
            }

    ExperimentLog(args.experiments, tenant_id=args.tenant).log(
        "irreplaceability_validation",
        data_version=data_version_of(all_matches) if all_matches else _files_version(all_results),
        versions={"irreplaceability": IRR_VERSION},
        params={
            "competitions": leagues,
            "network": network,
            "phase_group": phase.value,
            "min_minutes": args.min_minutes,
            "min_share": args.min_share,
        },
        metrics=metrics,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
