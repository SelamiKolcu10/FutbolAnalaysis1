"""Bir oyuncuya en çok benzeyen oyuncuları faz grubu başına listeler.

Kullanım:
    uv run python -m nf_pipelines.similar_players --player "De Bruyne"
    uv run python -m nf_pipelines.similar_players --player "Kanté" --scope squad --method netmf
"""

import argparse
import sys
import unicodedata
from pathlib import Path

from nf_core import Player, Team
from nf_engines import PhaseGroup
from nf_engines.similarity import Scope, SimilarityRequest, methods, similar_players
from nf_storage.canonical import CanonicalParquetStore


def _fold(text: str) -> str:
    """Aksan ve büyük/küçük harf duyarsız arama için sadeleştirir."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--player", required=True, help="ad parçası (aksan duyarsız)")
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--competition", default="wyscout:364")
    parser.add_argument("--method", default="simrank", choices=methods.names())
    parser.add_argument("--scope", default="league", choices=[s.value for s in Scope])
    parser.add_argument("--min-minutes", type=float, default=900.0)
    parser.add_argument("--top", type=int, default=10)
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    league = store.read_all_match_data(args.competition)
    names = {p.player_id: p.name for p in store.read("players") if isinstance(p, Player)}
    teams = {t.team_id: t.name for t in store.read("teams") if isinstance(t, Team)}
    playing = {a.player_id for md in league for a in md.appearances}
    needle = _fold(args.player)
    found = sorted(pid for pid in playing if needle in _fold(names.get(pid, pid)))
    if len(found) != 1:
        options = ", ".join(names.get(p, p) for p in found[:10]) or "yok"
        print(f"'{args.player}' için tek oyuncu bulunamadı. Eşleşenler: {options}")
        return 1
    query = found[0]
    for group in PhaseGroup:
        request = SimilarityRequest(
            query_player_id=query,
            method=args.method,
            phase_group=group,
            scope=Scope(args.scope),
            min_minutes=args.min_minutes,
            top_n=args.top,
        )
        try:
            result = similar_players(league, request)
        except ValueError as exc:
            print(exc)
            return 1
        print(f"\n{names.get(query, query)} — {group.value} ({args.method}, {args.scope})")
        for i, r in enumerate(result.ranking, 1):
            team = teams.get(r.team_id, r.team_id)
            print(f"{i:>3}. {r.score:.3f}  {names.get(r.player_id, r.player_id)} ({team})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
