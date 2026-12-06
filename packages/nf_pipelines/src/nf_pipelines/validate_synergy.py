"""Sinerji kalıcılık sınaması (Faz 7d, önceden konan kural).

Kullanım:
    uv run python -m nf_pipelines.validate_synergy

Her takımın maçları tarih sırasıyla tek/çift iki yarıya ayrılır; her yarıda sinerji (ortak ≥ 270
dk). İki yarıda da bulunan ikililerin oranı (hücum: paslaşma, savunma: pres zinciri) üç lig
birleşik ve lig lig sınanır. Çıktı: `<out>/synergy.json`, `.md`; deney kaydı.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

from nf_core import MatchData
from nf_engines import PhaseGroup
from nf_engines.common import PlayerSummary, data_version_of, team_matches
from nf_engines.synergy import SynergyRequest, SynergyResult, synergy
from nf_engines.synergy.engine import VERSION
from nf_pipelines.build_profiles import competition_ids
from nf_storage.canonical import CanonicalParquetStore
from nf_storage.experiments import ExperimentLog
from nf_validation.synergy_stability import PairRate, stability

MIN_PAIR_MINUTES = 270.0
PHASES = (PhaseGroup.IN_POSSESSION, PhaseGroup.OUT_OF_POSSESSION)


def _rate(pair_result: SynergyResult, phase: PhaseGroup) -> dict[tuple[str, str], float]:
    attack = phase is PhaseGroup.IN_POSSESSION
    return {p.players: p.passes_per90 if attack else p.press_per90 for p in pair_result.pairs}


def league_pairs(league: Sequence[MatchData], phase: PhaseGroup) -> list[PairRate]:
    position = PlayerSummary(league).position
    teams = sorted({t for md in league for t in (md.match.home_team_id, md.match.away_team_id)})
    pairs: list[PairRate] = []
    for team in teams:
        own = sorted(
            team_matches(league, team),
            key=lambda md: (md.match.kickoff or datetime.min, md.match.match_id),
        )
        request = SynergyRequest(team_id=team, phase_group=phase, min_pair_minutes=MIN_PAIR_MINUTES)
        a = _rate(synergy(own[0::2], request), phase)
        b = _rate(synergy(own[1::2], request), phase)
        for key in sorted(set(a) & set(b)):
            pos = "-".join(sorted(position.get(p) or "?" for p in key))
            pairs.append(PairRate(team, key, pos, a[key], b[key]))
    return pairs


def evaluate(leagues: dict[str, list[MatchData]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for phase in PHASES:
        per_league = {c: league_pairs(ms, phase) for c, ms in leagues.items()}
        pooled = [p for ps in per_league.values() for p in ps]
        result[phase.value] = {
            "pooled": asdict(stability(pooled)),
            "leagues": {c: asdict(stability(ps)) for c, ps in per_league.items()},
        }
    result["passed"] = {
        p.value: result[p.value]["pooled"]["verdict"] == "pair_specific" for p in PHASES
    }
    return result


def markdown(r: dict[str, Any]) -> str:
    lines = [
        "| bileşen | küme | ikili | ham ρ | artık ρ [%95] | karar |",
        "|---|---|---|---|---|---|",
    ]
    for phase in PHASES:
        part = r[phase.value]
        rows = [("birleşik", part["pooled"])] + list(part["leagues"].items())
        for name, s in rows:
            lines.append(
                f"| {phase.value} | {name} | {s['n']} | {s['raw_rho']:+.2f} | "
                f"{s['residual_rho']:+.2f} [{s['ci_low']:+.2f}, {s['ci_high']:+.2f}] | "
                f"{s['verdict']} |"
            )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--experiments", type=Path, default=Path("data/experiments"))
    parser.add_argument("--out", type=Path, default=Path("data/out/validation/faz7d"))
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    leagues = {c: store.read_all_match_data(c) for c in competition_ids(store, None)}
    result = evaluate(leagues)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "synergy.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    table = markdown(result)
    (args.out / "synergy.md").write_text(table + "\n", encoding="utf-8")
    ExperimentLog(args.experiments, tenant_id=args.tenant).log(
        "synergy_stability",
        data_version=data_version_of([md for ms in leagues.values() for md in ms]),
        versions={"synergy": VERSION},
        params={"min_pair_minutes": MIN_PAIR_MINUTES, "split": "odd_even_by_date"},
        metrics=result,
    )
    print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
