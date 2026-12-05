"""Ligdeki her takım ve faz grubu için rol profillerini üretir, sonuç katmanına yazar.

Kullanım:
    uv run python -m nf_pipelines.build_profiles --competition wyscout:364

Çıktı: `--backend parquet` →
`<results>/<kiracı>/{role_profiles,teams,impacts,replacements}.parquet` (git'e girmez);
`--backend mongo` → MongoDB `results_<koleksiyon>` (`.env`). Bölge payları
`nf_core.DEFAULT_GRID.zones()` sırasıyladır. `impacts`: hücum fazı vazgeçilmezlik (simüle +
gözlenen etki, düzenli oyuncular). `replacements`: aynı düzenli oyuncuların olası ve gözlenen
yedeği (faz grubundan bağımsız).
"""

import argparse
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from nf_core import Competition, MatchData, Player, Season, Team
from nf_engines import PhaseGroup
from nf_engines.irreplaceability import (
    IrreplaceabilityRequest,
    IrreplaceabilityResult,
    irreplaceability,
)
from nf_engines.replacement import ReplacementRequest, ReplacementResult, replacement
from nf_engines.role import RoleRequest, role_profiles
from nf_pipelines.result_stores import BACKENDS, open_result_store
from nf_storage.canonical import CanonicalParquetStore


def profile_rows(
    league: Sequence[MatchData],
    groups: Sequence[PhaseGroup],
    names: dict[str, str],
    min_minutes: float = 0.0,
    short_names: Mapping[str, str] | None = None,
) -> list[dict[str, Any]]:
    teams = sorted(
        {md.match.home_team_id for md in league} | {md.match.away_team_id for md in league}
    )
    rows = []
    for team in teams:
        for group in groups:
            result = role_profiles(
                league, RoleRequest(team_id=team, phase_group=group, min_minutes=min_minutes)
            )
            prov = result.provenance
            for p in result.profiles:
                row = p.model_dump(mode="json")
                row["player_name"] = names.get(p.player_id, p.player_id)
                row["player_short_name"] = (short_names or {}).get(p.player_id)
                row["data_version"] = prov.data_version
                row["algorithm_version"] = prov.algorithm_version
                row["provenance_key"] = prov.cache_key()
                rows.append(row)
    return rows


def team_rows(
    profiles: Sequence[Mapping[str, Any]], names: Mapping[str, str], league: Mapping[str, str]
) -> list[dict[str, Any]]:
    """Profili olan takımlar (`teams` koleksiyonu): ad, lig (`competition_id`,
    `competition_name`, `season`) ve farklı oyuncu sayısı."""
    players: dict[str, set[str]] = {}
    for p in profiles:
        players.setdefault(p["team_id"], set()).add(p["player_id"])
    return [
        {
            "team_id": team,
            "name": names.get(team, team),
            **league,
            "players": len(members),
        }
        for team, members in sorted(players.items())
    ]


def impact_rows(
    results: Sequence[IrreplaceabilityResult],
    names: Mapping[str, str],
    short_names: Mapping[str, str] | None = None,
) -> list[dict[str, Any]]:
    """`impacts` koleksiyonu: takım × düzenli oyuncu; simüle ve gözlenen etki yan yana, takımın
    sezon taban değerleriyle (istemci göreli düşüşü mutlak değere çevirebilsin)."""
    rows = []
    for result in results:
        prov = result.provenance
        for p in result.players:
            rows.append(
                {
                    "team_id": result.team_id,
                    "phase_group": result.phase_group.value,
                    "player_id": p.player_id,
                    "player_name": names.get(p.player_id, p.player_id),
                    "player_short_name": (short_names or {}).get(p.player_id),
                    "simulated": dict(p.simulated),
                    "observed": p.observed.model_dump(mode="json") if p.observed else None,
                    "baseline": dict(result.baseline),
                    "data_version": prov.data_version,
                    "algorithm_version": prov.algorithm_version,
                    "provenance_key": prov.cache_key(),
                }
            )
    return rows


def replacement_rows(
    results: Sequence[ReplacementResult],
    names: Mapping[str, str],
    short_names: Mapping[str, str] | None = None,
) -> list[dict[str, Any]]:
    """`replacements` koleksiyonu: takım × düzenli oyuncu; olası yedek (kural sırası) ve gözlenen
    yedek (maç sayısıyla), adaylar adlarıyla (çoğu düzenli oyuncu değildir, profilde adı yok)."""
    short = short_names or {}

    def named(player_id: str) -> dict[str, Any]:
        return {
            "player_id": player_id,
            "player_name": names.get(player_id, player_id),
            "player_short_name": short.get(player_id),
        }

    rows = []
    for result in results:
        prov = result.provenance
        for p in result.players:
            rows.append(
                {
                    "team_id": result.team_id,
                    "player_id": p.player_id,
                    "position": p.position,
                    "likely": [
                        {**named(c.player_id), "position": c.position, "minutes": c.minutes}
                        for c in p.likely
                    ],
                    "observed": [{**named(o.player_id), "matches": o.matches} for o in p.observed],
                    "ambiguous": p.ambiguous,
                    "data_version": prov.data_version,
                    "algorithm_version": prov.algorithm_version,
                    "provenance_key": prov.cache_key(),
                }
            )
    return rows


def team_replacements(league: Sequence[MatchData]) -> list[ReplacementResult]:
    teams = sorted(
        {md.match.home_team_id for md in league} | {md.match.away_team_id for md in league}
    )
    return [replacement(league, ReplacementRequest(team_id=t)) for t in teams]


def team_impacts(league: Sequence[MatchData]) -> list[IrreplaceabilityResult]:
    """Her takım için hücum fazı vazgeçilmezlik sonucu (Faz 3 doğrulaması bu fazda)."""
    teams = sorted(
        {md.match.home_team_id for md in league} | {md.match.away_team_id for md in league}
    )
    return [irreplaceability(league, IrreplaceabilityRequest(team_id=t)) for t in teams]


def league_label(store: CanonicalParquetStore, competition_id: str) -> dict[str, str]:
    comp = {
        c.competition_id: c.name for c in store.read("competitions") if isinstance(c, Competition)
    }
    seasons = [
        s.name
        for s in store.read("seasons")
        if isinstance(s, Season) and s.competition_id == competition_id
    ]
    return {
        "competition_id": competition_id,
        "competition_name": comp.get(competition_id, competition_id),
        "season": ", ".join(sorted(seasons)),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--results", type=Path, default=Path("data/results"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--competition", default="wyscout:364")
    parser.add_argument("--min-minutes", type=float, default=0.0)
    parser.add_argument("--backend", choices=BACKENDS, default="parquet")
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    league = store.read_all_match_data(args.competition)
    players = [p for p in store.read("players") if isinstance(p, Player)]
    names = {p.player_id: p.name for p in players}
    short = {p.player_id: p.short_name for p in players if p.short_name}
    rows = profile_rows(league, list(PhaseGroup), names, args.min_minutes, short)
    out = open_result_store(args.backend, results_root=args.results, tenant=args.tenant)
    out.write("role_profiles", rows)
    team_names = {t.team_id: t.name for t in store.read("teams") if isinstance(t, Team)}
    teams = team_rows(rows, team_names, league_label(store, args.competition))
    out.write("teams", teams)
    impacts = impact_rows(team_impacts(league), names, short)
    out.write("impacts", impacts)
    replacements = replacement_rows(team_replacements(league), names, short)
    out.write("replacements", replacements)
    print(
        f"{len(rows)} profil, {len(teams)} takım, {len(impacts)} etki, "
        f"{len(replacements)} yedek satırı yazıldı ({args.backend}, kiracı {args.tenant})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
