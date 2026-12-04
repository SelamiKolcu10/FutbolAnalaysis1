"""Ligdeki her takım için sezonluk pas ağı ve pres ağını sahada çizer (Faz 1 çıkışı).

Kullanım:
    uv run python -m nf_pipelines.draw_team_networks --competition wyscout:364

Çıktı: `<out>/<takım>_pas.png`, `<out>/<takım>_pres.png` (git'e girmez).
"""

import argparse
import re
import sys
from pathlib import Path

from nf_core import MatchData, Player, Team
from nf_graph.builders import build
from nf_pipelines.plots import draw_network
from nf_storage.canonical import CanonicalParquetStore


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _short(name: str) -> str:
    """Grafikte etiket: baş harf + soyadı ("David Silva" → "D. Silva"); aynı soyadlıları ayırır."""
    parts = name.replace("\xad", "").split()
    if len(parts) < 2:
        return parts[0] if parts else name
    return f"{parts[0][0]}. {parts[-1]}"


def draw_team(league: list[MatchData], team: Team, names: dict[str, str], out: Path) -> list[Path]:
    matches = [
        md for md in league if team.team_id in (md.match.home_team_id, md.match.away_team_id)
    ]
    passes = build("pass_network", matches, team_id=team.team_id)
    positions = {
        n.node_id: (float(n.attrs["x"]), float(n.attrs["y"]))  # type: ignore[arg-type]
        for n in passes.nodes
        if n.attrs.get("x") is not None
    }
    volume = {n.node_id: float(n.attrs["passes"]) for n in passes.nodes}  # type: ignore[arg-type]
    labels = {pid: _short(names.get(pid, pid)) for pid in positions}
    season = f"{len(matches)} maç"
    paths = [
        draw_network(
            passes,
            positions,
            volume,
            labels,
            f"{team.name} — pas ağı",
            f"{season} · düğüm: ort. konum, boyut: pas sayısı · kenar: iki yönlü başarılı pas",
            out / f"{_slug(team.name)}_pas.png",
        )
    ]
    chain = build("defensive_chain", matches, team_id=team.team_id)
    involvement: dict[str, float] = {}
    for e in chain.edges:
        involvement[e.source] = involvement.get(e.source, 0.0) + e.weight
        involvement[e.target] = involvement.get(e.target, 0.0) + e.weight
    paths.append(
        draw_network(
            chain,
            positions,
            involvement,
            labels,
            f"{team.name} — pres ağı",
            f"{season} · kenar: A savunma aksiyonu, 5 sn içinde B topu kazandı · konum: tüm"
            " aksiyonların ortalaması",
            out / f"{_slug(team.name)}_pres.png",
            min_edge_share=0.2,
        )
    )
    return paths


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--competition", default="wyscout:364")
    parser.add_argument("--out", type=Path, default=Path("data/out/networks"))
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    league = store.read_all_match_data(args.competition)
    names = {p.player_id: p.name for p in store.read("players") if isinstance(p, Player)}
    team_ids = {md.match.home_team_id for md in league}
    teams = sorted(
        (t for t in store.read("teams") if isinstance(t, Team) and t.team_id in team_ids),
        key=lambda t: t.name,
    )
    for team in teams:
        for path in draw_team(league, team, names, args.out):
            print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
