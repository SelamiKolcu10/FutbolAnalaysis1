"""Sinerji etkinliği (Faz 7e, önceden konan kural).

Kullanım:
    uv run python -m nf_pipelines.validate_synergy_effect

Her takımın hücum sinerjisi ikilileri (ortak ≥ 270 dk) için birlikte / ayrı (yalnız biri sahada,
≥ 270 dk) takım xT/90 farkı; Spearman(sinerji skoru, fark), üç lig birleşik + lig lig. Kural:
birleşik ρ > 0 ve %95 alt sınır > 0. Çıktı: `<out>/synergy_effect.json`, `.md`; deney kaydı.
"""

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any

from nf_core import MatchData
from nf_engines.common import data_version_of
from nf_engines.synergy import SynergyRequest, synergy
from nf_engines.synergy.engine import VERSION
from nf_pipelines.build_profiles import competition_ids
from nf_storage.canonical import CanonicalParquetStore
from nf_storage.experiments import ExperimentLog
from nf_validation.synergy_effect import (
    MIN_APART_MINUTES,
    PairEffect,
    TeamTimeline,
    pair_effect,
    rank_correlation,
)

MIN_PAIR_MINUTES = 270.0


def league_effects(league: list[MatchData]) -> list[PairEffect]:
    teams = sorted({t for md in league for t in (md.match.home_team_id, md.match.away_team_id)})
    effects: list[PairEffect] = []
    for team in teams:
        result = synergy(league, SynergyRequest(team_id=team, min_pair_minutes=MIN_PAIR_MINUTES))
        timeline = TeamTimeline(league, team)
        for p in result.pairs:
            e = pair_effect(timeline, p.players, p.score)
            if e.apart_minutes >= MIN_APART_MINUTES:
                effects.append(e)
    return effects


def _summary(effects: list[PairEffect]) -> dict[str, Any]:
    rho, low, high = rank_correlation([(e.score, e.effect) for e in effects])
    top = [e.effect for e in effects if e.score >= 0.75]
    bottom = [e.effect for e in effects if e.score <= 0.25]
    return {
        "n": len(effects),
        "rho": round(rho, 4),
        "ci_low": round(low, 4),
        "ci_high": round(high, 4),
        "mean_effect_top_quartile": round(statistics.fmean(top), 4) if top else None,
        "mean_effect_bottom_quartile": round(statistics.fmean(bottom), 4) if bottom else None,
    }


def evaluate(leagues: dict[str, list[MatchData]]) -> dict[str, Any]:
    per = {c: league_effects(ms) for c, ms in leagues.items()}
    pooled = _summary([e for es in per.values() for e in es])
    return {
        "pooled": pooled,
        "leagues": {c: _summary(es) for c, es in per.items()},
        "passed": pooled["rho"] > 0 and pooled["ci_low"] > 0,
    }


def markdown(r: dict[str, Any]) -> str:
    lines = [
        "| küme | ikili | ρ [%95] | ort. fark: skor ≥ 0,75 | skor ≤ 0,25 |",
        "|---|---|---|---|---|",
    ]
    for name, s in [("birleşik", r["pooled"]), *r["leagues"].items()]:
        top, bot = s["mean_effect_top_quartile"], s["mean_effect_bottom_quartile"]
        lines.append(
            f"| {name} | {s['n']} | {s['rho']:+.3f} [{s['ci_low']:+.3f}, {s['ci_high']:+.3f}] | "
            f"{'—' if top is None else f'{top:+.3f}'} | {'—' if bot is None else f'{bot:+.3f}'} |"
        )
    lines += ["", f"Kural (ρ > 0 ve alt sınır > 0): **{'GEÇTİ' if r['passed'] else 'GEÇMEDİ'}**"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--experiments", type=Path, default=Path("data/experiments"))
    parser.add_argument("--out", type=Path, default=Path("data/out/validation/faz7e"))
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    leagues = {c: store.read_all_match_data(c) for c in competition_ids(store, None)}
    result = evaluate(leagues)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "synergy_effect.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    table = markdown(result)
    (args.out / "synergy_effect.md").write_text(table + "\n", encoding="utf-8")
    ExperimentLog(args.experiments, tenant_id=args.tenant).log(
        "synergy_effect",
        data_version=data_version_of([md for ms in leagues.values() for md in ms]),
        versions={"synergy": VERSION},
        params={"min_pair_minutes": MIN_PAIR_MINUTES, "min_apart_minutes": MIN_APART_MINUTES},
        metrics=result,
    )
    print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
