"""Kimliksiz CoverNetwork doğrulaması (Faz 6f, önceden konan kural).

Kullanım:
    uv run python -m nf_pipelines.validate_cover

Karesi olan maçlardaki tüm çıkışlar (iki takım) toplanır; yarı-yarı güvenilirlik (tek/çift maç,
tarih sırası) ve betimleme. Odak takım = en çok maçı olan takım; onun `cover_network` grafının
oyuncu öznitelikleri rapora girer. Çıktı: `<out>/cover.json`, `.md`; deney kaydı.
"""

import argparse
import json
import sys
from collections import Counter
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from nf_core import MatchData
from nf_engines.common import data_version_of
from nf_graph.builders import build
from nf_graph.builders.cover_network import VERSION, Engagement, cover_engagements
from nf_pipelines.names import load_names
from nf_storage.canonical import CanonicalParquetStore
from nf_storage.experiments import ExperimentLog
from nf_validation.cover import describe, split_half_reliability


def evaluate(matches: Sequence[MatchData], names: dict[str, str] | None = None) -> dict[str, Any]:
    framed = sorted(
        (md for md in matches if md.freeze_frames),
        key=lambda md: (md.match.kickoff or datetime.min, md.match.match_id),
    )
    by_match: dict[str, list[Engagement]] = {
        md.match.match_id: cover_engagements(md) for md in framed
    }
    order = [md.match.match_id for md in framed]
    reliability = split_half_reliability(by_match, order)
    focus = Counter(
        t for md in framed for t in (md.match.home_team_id, md.match.away_team_id)
    ).most_common(1)
    focus_team = focus[0][0] if focus else None
    everything = [e for es in by_match.values() for e in es]
    players: list[dict[str, Any]] = []
    if focus_team is not None:
        graph = build("cover_network", framed, team_id=focus_team)
        players = sorted(
            (
                {"player_id": n.node_id, "name": (names or {}).get(n.node_id, n.node_id), **n.attrs}
                for n in graph.nodes
                if n.kind == "player"
            ),
            key=lambda p: -int(p["engagements"]),
        )
    return {
        "matches": len(framed),
        "builder_version": VERSION,
        "reliability": {
            "players": reliability.players,
            "rho": None if reliability.rho is None else round(reliability.rho, 4),
            "verdict": reliability.verdict.value,
            "rates": {
                (names or {}).get(p, p): [round(a, 3), round(b, 3)]
                for p, (a, b) in reliability.rates.items()
            },
        },
        "all": describe(everything),
        "focus_team": focus_team,
        "focus": describe([e for e in everything if e.team_id == focus_team]),
        "opponents": describe([e for e in everything if e.team_id != focus_team]),
        "focus_players": players,
    }


def _pct(v: float | None) -> str:
    return "—" if v is None else f"{v:.2f}"


def markdown(r: dict[str, Any]) -> str:
    rel = r["reliability"]
    lines = [
        f"Maç: {r['matches']} · yarı-yarı güvenilirlik: oyuncu {rel['players']}, "
        f"ρ = {_pct(rel['rho'])} → **{rel['verdict']}**",
        "",
        "| küme | çıkış | örtme | savunma 1/3 | orta 1/3 | hücum 1/3 |",
        "|---|---|---|---|---|---|",
    ]
    for key in ("all", "focus", "opponents"):
        d = r[key]
        t = d["by_third"]
        lines.append(
            f"| {key} | {d['engagements']} | {_pct(d['cover_rate'])} | "
            + " | ".join(
                f"{_pct(t[k]['cover_rate'])} ({t[k]['n']})"
                for k in ("defensive", "middle", "attacking")
            )
            + " |"
        )
    lines += ["", "| oyuncu | çıkış | örtme oranı | medyan uzaklık (m) |", "|---|---|---|---|"]
    for p in r["focus_players"][:15]:
        lines.append(
            f"| {p['name']} | {p['engagements']} | {_pct(p['cover_rate'])} | "
            f"{_pct(p['median_cover_distance'])} |"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="statsbomb_open")
    parser.add_argument("--experiments", type=Path, default=Path("data/experiments"))
    parser.add_argument("--out", type=Path, default=Path("data/out/validation/faz6f"))
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    matches = list(store.read_all_match_data())
    if not any(md.freeze_frames for md in matches):
        print(f"'{args.tenant}' kiracısında donmuş kare yok; önce load_statsbomb_open koşun")
        return 1
    _, names, _ = load_names(store)
    result = evaluate(matches, names)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "cover.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    table = markdown(result)
    (args.out / "cover.md").write_text(table + "\n", encoding="utf-8")
    ExperimentLog(args.experiments, tenant_id=args.tenant).log(
        "cover_network",
        data_version=data_version_of([md for md in matches if md.freeze_frames]),
        versions={"cover_network": VERSION},
        params={"focus_team": result["focus_team"]},
        metrics={"reliability": result["reliability"], "all": result["all"]},
    )
    print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
