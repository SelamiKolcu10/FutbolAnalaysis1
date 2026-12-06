"""Ligdeki her takım ve faz grubu için rol profillerini üretir, sonuç katmanına yazar.

Kullanım:
    uv run python -m nf_pipelines.build_profiles                          # tüm ligler
    uv run python -m nf_pipelines.build_profiles --competition wyscout:364

`--competition` tekrarlanabilir; verilmezse kanonik depodaki tüm ligler. Her lig ayrı hesaplanır,
koleksiyonlar tek seferde yazılır (yazmak koleksiyonu yeniler: yalnız verilen ligler kalır).

Çıktı: `--backend parquet` → `<results>/<kiracı>/<koleksiyon>.parquet`
(role_profiles, teams, impacts, replacements, match_reports…; git'e girmez);
`--backend mongo` → MongoDB `results_<koleksiyon>` (`.env`). Bölge payları
`nf_core.DEFAULT_GRID.zones()` sırasıyladır. `impacts`: vazgeçilmezlik (simüle +
gözlenen etki, düzenli oyuncular) — hücum: pas ağı; savunma: pres zinciri hacmi (Faz 6g).
`replacements`: aynı düzenli oyuncuların olası ve gözlenen
yedeği (faz grubundan bağımsız). `similar`: uygun oyuncu (≥ 900 dk, kaleci hariç) × faz grubu
için SimRank'e göre en benzer 10 oyuncu; havuz `--similar-pool` (`all`: verilen tüm ligler,
`league`: oyuncunun kendi ligi; varsayılan, Faz 5h karar kuralı: birleşik havuzda
hücum Hit@10 0,56 < 0,60). `similar_other_leagues` (Faz 5i): aynı satır şeması; birleşik havuzda
oyuncunun kendi ligi dışındaki en benzer 10 oyuncu, `competition_id` = dışlanan lig (tek lig
verilirse boş yazılır). `sources` (Faz 6c): işlenen liglerin lisans etiketleri; sonuçlar
bunların kısıtlarını miras alır, etiketsiz lig `unknown` (izinsiz) olarak yazılır.
"""

import argparse
import sys
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from nf_adapters.wyscout.team_identity import identity_for
from nf_core import (
    Competition,
    DataLicense,
    DatasetRecord,
    Match,
    MatchData,
    Player,
    Season,
    Team,
)
from nf_engines import PhaseGroup
from nf_engines.irreplaceability import (
    IrreplaceabilityRequest,
    IrreplaceabilityResult,
    irreplaceability,
)
from nf_engines.match_report import MatchReport, match_reports
from nf_engines.replacement import ReplacementRequest, ReplacementResult, replacement
from nf_engines.role import RoleRequest, role_profiles
from nf_engines.similarity import (
    PoolDigest,
    SimilarityRequest,
    SimilarityResult,
    similar_players_many_digest,
)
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
    profiles: Sequence[Mapping[str, Any]],
    names: Mapping[str, str],
    league: Mapping[str, str | None],
) -> list[dict[str, Any]]:
    """Profili olan takımlar (`teams` koleksiyonu): ad, lig (`competition_id`,
    `competition_name`, `country`, `season`), farklı oyuncu sayısı ve görsel kimlik (`code`,
    `primary_color`, `secondary_color`; Faz 9)."""
    players: dict[str, set[str]] = {}
    for p in profiles:
        players.setdefault(p["team_id"], set()).add(p["player_id"])
    return [
        {
            "team_id": team,
            "name": names.get(team, team),
            **league,
            "players": len(members),
            **identity_for(team, names.get(team, team)).model_dump(),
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
                    "network": result.network,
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


def similarity_rows(
    results: Sequence[SimilarityResult],
    names: Mapping[str, str],
    short_names: Mapping[str, str] | None = None,
    competition_id: str | None = None,
) -> list[dict[str, Any]]:
    """`similar` koleksiyonu: oyuncu × havuz ligi × faz grubu; sıralama 1'den başlar, adlarla
    (skor kalibre değil, Faz 2: istemci yüzde olarak göstermez). `competition_id`: havuzun ligi
    (`None` = birleşik havuz); sezon içinde lig değiştiren oyuncu her ligde ayrı satır alır."""
    short = short_names or {}
    rows = []
    for result in results:
        prov = result.provenance
        rows.append(
            {
                "player_id": result.query_player_id,
                "competition_id": competition_id,
                "phase_group": result.phase_group.value,
                "method": result.method,
                "ranking": [
                    {
                        "rank": i,
                        "player_id": s.player_id,
                        "team_id": s.team_id,
                        "player_name": names.get(s.player_id, s.player_id),
                        "player_short_name": short.get(s.player_id),
                        "score": s.score,
                    }
                    for i, s in enumerate(result.ranking, start=1)
                ],
                "data_version": prov.data_version,
                "algorithm_version": prov.algorithm_version,
                "provenance_key": prov.cache_key(),
            }
        )
    return rows


SIMILAR_POOLS = ("all", "league")
SIMILAR_TOP_N = 10


def similar_results(
    pool: Sequence[MatchData], groups: Sequence[PhaseGroup], top_n: int = SIMILAR_TOP_N
) -> list[SimilarityResult]:
    """Havuzdaki her uygun oyuncu için faz grubu başına benzerlik; matris faz başına bir kez
    hesaplanır, uygun olmayan oyuncu (dakika az, kaleci) sonuçta yer almaz."""
    return similar_results_digest(PoolDigest.of(pool, groups), groups, top_n)


def similar_results_digest(
    digest: PoolDigest, groups: Sequence[PhaseGroup], top_n: int = SIMILAR_TOP_N
) -> list[SimilarityResult]:
    """`similar_results` ile aynı, maç nesneleri yerine lig özetinden (Faz 8b, bellek)."""
    players = sorted(digest.minutes)
    results: list[SimilarityResult] = []
    for group in groups:
        requests = [
            SimilarityRequest(query_player_id=p, phase_group=group, top_n=top_n) for p in players
        ]
        results.extend(similar_players_many_digest(digest, requests).values())
    return results


def other_league_ranking(
    result: SimilarityResult,
    league_of_team: Mapping[str, str],
    competition_id: str,
    top_n: int = SIMILAR_TOP_N,
) -> SimilarityResult:
    """Sıralamadan `competition_id` ligindeki adayları çıkarır (adayın ligi = sıralamadaki
    takımının ligi), sırayı koruyup ilk `top_n`'i bırakır."""
    kept = tuple(s for s in result.ranking if league_of_team.get(s.team_id) != competition_id)
    prov = result.provenance
    params = {**prov.params, "top_n": top_n, "exclude_competition_id": competition_id}
    return result.model_copy(
        update={"ranking": kept[:top_n], "provenance": prov.model_copy(update={"params": params})}
    )


def other_league_results(
    matches_by_league: Mapping[str, Sequence[MatchData]],
    groups: Sequence[PhaseGroup],
    top_n: int = SIMILAR_TOP_N,
) -> list[tuple[str, SimilarityResult]]:
    """ "Diğer liglerde benzer roller" (Faz 5i): tüm liglerin birleşik havuzunda faz başına tek
    matris; oyuncu oynadığı her lig için o lig dışındaki en benzer `top_n` oyuncuyu alır (sezon
    içinde lig değiştiren oyuncu iki satır, birleşik havuzda tek örnek). Tek lig: boş."""
    if len(matches_by_league) < 2:
        return []
    return other_league_results_digest(
        {league: PoolDigest.of(ms, groups) for league, ms in matches_by_league.items()},
        {league: teams_of(ms) for league, ms in matches_by_league.items()},
        groups,
        top_n,
    )


def teams_of(matches: Sequence[MatchData]) -> set[str]:
    return {t for md in matches for t in (md.match.home_team_id, md.match.away_team_id)}


def other_league_results_digest(
    digests: Mapping[str, PoolDigest],
    teams_by_league: Mapping[str, set[str]],
    groups: Sequence[PhaseGroup],
    top_n: int = SIMILAR_TOP_N,
) -> list[tuple[str, SimilarityResult]]:
    """`other_league_results` ile aynı, lig özetlerinden (birleşik havuz = özetlerin birleşimi,
    lig sırasıyla)."""
    if len(digests) < 2:
        return []
    league_of_team = {team: league for league, teams in teams_by_league.items() for team in teams}
    leagues_of_player: dict[str, set[str]] = {}
    for league, d in digests.items():
        for pid in d.minutes:
            leagues_of_player.setdefault(pid, set()).add(league)
    pool = PoolDigest.merge(list(digests.values()))
    players = sorted(leagues_of_player)
    out: list[tuple[str, SimilarityResult]] = []
    for group in groups:
        requests = [  # tam sıralama: kendi ligi çıkınca da top_n kalsın
            SimilarityRequest(query_player_id=p, phase_group=group, top_n=len(players))
            for p in players
        ]
        found = similar_players_many_digest(pool, requests)
        for p in players:
            if p in found:
                for league in sorted(leagues_of_player[p]):
                    out.append(
                        (league, other_league_ranking(found[p], league_of_team, league, top_n))
                    )
    return out


def team_replacements(league: Sequence[MatchData]) -> list[ReplacementResult]:
    teams = sorted(
        {md.match.home_team_id for md in league} | {md.match.away_team_id for md in league}
    )
    return [replacement(league, ReplacementRequest(team_id=t)) for t in teams]


# Savunma vazgeçilmezliği (Faz 6g): pres zinciri, yalnız kuralı geçen hacim metriği
DEFENSIVE_IMPACT = IrreplaceabilityRequest(
    team_id="_",
    network="defensive_chain",
    phase_group=PhaseGroup.OUT_OF_POSSESSION,
    metrics=("pass_volume",),
)


def team_impact_requests(team_id: str) -> list[IrreplaceabilityRequest]:
    """Hücum (pas ağı, Faz 3) ve savunma (pres zinciri, Faz 6g) vazgeçilmezliği."""
    return [
        IrreplaceabilityRequest(team_id=team_id),
        DEFENSIVE_IMPACT.model_copy(update={"team_id": team_id}),
    ]


def team_impacts(league: Sequence[MatchData]) -> list[IrreplaceabilityResult]:
    """Her takım için hücum ve savunma vazgeçilmezlik sonuçları."""
    teams = sorted(
        {md.match.home_team_id for md in league} | {md.match.away_team_id for md in league}
    )
    return [irreplaceability(league, r) for t in teams for r in team_impact_requests(t)]


def league_label(store: CanonicalParquetStore, competition_id: str) -> dict[str, str | None]:
    comps = {c.competition_id: c for c in store.read("competitions") if isinstance(c, Competition)}
    comp = comps.get(competition_id)
    seasons = [
        s.name
        for s in store.read("seasons")
        if isinstance(s, Season) and s.competition_id == competition_id
    ]
    return {
        "competition_id": competition_id,
        "competition_name": comp.name if comp else competition_id,
        "country": comp.country if comp else None,
        "season": ", ".join(sorted(seasons)),
    }


def competition_ids(store: CanonicalParquetStore, requested: Sequence[str] | None) -> list[str]:
    """İstenen ligler (verilmezse depodaki tümü, sıralı). Bilinmeyen lig hatadır: boş sonuç
    yazmak mevcut koleksiyonları silerdi."""
    known = sorted(
        {c.competition_id for c in store.read("competitions") if isinstance(c, Competition)}
    )
    if not requested:
        return known
    unknown = [c for c in requested if c not in known]
    if unknown:
        raise ValueError(f"kanonik depoda olmayan lig: {', '.join(unknown)} (mevcut: {known})")
    return list(dict.fromkeys(requested))


UNKNOWN_LICENSE = DataLicense(
    license_id="unknown",
    name="Lisans etiketi yok",
    commercial_use=False,
    redistribution=False,
    notes="kanonik depoda etiket yok; kaynak doğrulanana kadar kısıtlı",
)


def source_rows(store: CanonicalParquetStore, leagues: Sequence[str]) -> list[dict[str, Any]]:
    """İşlenen liglerin lisans etiketleri (lig sırasıyla); etiketsiz lig `unknown` kaydı alır."""
    records = [r for r in store.read("datasets") if isinstance(r, DatasetRecord)]
    rows: list[dict[str, Any]] = []
    for competition_id in leagues:
        tagged = [r for r in records if r.competition_id == competition_id]
        if not tagged:
            print(f"uyarı: {competition_id} için lisans etiketi yok → 'unknown' yazılıyor")
            tagged = [
                DatasetRecord.of(
                    UNKNOWN_LICENSE,
                    dataset_id=f"unknown:{competition_id}",
                    source="unknown",
                    competition_id=competition_id,
                )
            ]
        rows.extend(r.model_dump(mode="json") for r in tagged)
    return rows


def match_report_rows(
    reports: Sequence[MatchReport],
    matches: Mapping[str, Match],
    names: Mapping[str, str],
    short_names: Mapping[str, str],
    team_names: Mapping[str, str],
) -> list[dict[str, Any]]:
    """`match_reports` koleksiyonu: maç × takım; göstergeler, öne çıkanlar adlarıyla (Faz 7c)."""
    rows = []
    for r in reports:
        m = matches[r.match_id]
        prov = r.provenance
        rows.append(
            {
                "match_id": r.match_id,
                "competition_id": m.competition_id,
                "kickoff": m.kickoff.isoformat() if m.kickoff else None,
                "team_id": r.team_id,
                "team_name": team_names.get(r.team_id, r.team_id),
                "opponent_id": r.opponent_id,
                "opponent_name": team_names.get(r.opponent_id, r.opponent_id),
                "home": r.home,
                "goals_for": r.goals_for,
                "goals_against": r.goals_against,
                "indicators": [i.model_dump(mode="json") for i in r.indicators],
                "notable": list(r.notable),
                "standouts": [
                    {
                        "player_id": s.player_id,
                        "player_name": names.get(s.player_id, s.player_id),
                        "player_short_name": short_names.get(s.player_id),
                        "xt": s.xt,
                        "passes": s.passes,
                    }
                    for s in r.standouts
                ],
                "windows": [w.model_dump(mode="json") for w in r.windows],
                "hub_player_id": r.hub_player_id,
                "hub_player_name": names.get(r.hub_player_id, r.hub_player_id)
                if r.hub_player_id
                else None,
                "data_version": prov.data_version,
                "algorithm_version": prov.algorithm_version,
                "provenance_key": prov.cache_key(),
            }
        )
    return rows


def merge_collections(
    parts: Iterable[Mapping[str, Sequence[dict[str, Any]]]],
) -> dict[str, list[dict[str, Any]]]:
    """Lig lig üretilen koleksiyonları birleştirir (sıra korunur)."""
    merged: dict[str, list[dict[str, Any]]] = {}
    for part in parts:
        for name, rows in part.items():
            merged.setdefault(name, []).extend(rows)
    return merged


def league_collections(
    store: CanonicalParquetStore,
    competition_id: str,
    league: Sequence[MatchData],
    names: Mapping[str, str],
    short: Mapping[str, str],
    team_names: Mapping[str, str],
    min_minutes: float = 0.0,
) -> dict[str, list[dict[str, Any]]]:
    """Tek ligin koleksiyonları; motorlar yalnız bu ligin maçlarını görür."""
    rows = profile_rows(league, list(PhaseGroup), dict(names), min_minutes, short)
    return {
        "role_profiles": rows,
        "teams": team_rows(rows, team_names, league_label(store, competition_id)),
        "impacts": impact_rows(team_impacts(league), names, short),
        "replacements": replacement_rows(team_replacements(league), names, short),
        "match_reports": match_report_rows(
            match_reports(league),
            {md.match.match_id: md.match for md in league},
            names,
            short,
            team_names,
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--results", type=Path, default=Path("data/results"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--competition", action="append", dest="competitions")
    parser.add_argument("--min-minutes", type=float, default=0.0)
    parser.add_argument("--backend", choices=BACKENDS, default="parquet")
    parser.add_argument("--similar-pool", choices=SIMILAR_POOLS, default="league")
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    leagues = competition_ids(store, args.competitions)
    if not leagues:
        print(f"kanonik depoda lig yok: {store.base}")
        return 1
    players = [p for p in store.read("players") if isinstance(p, Player)]
    names = {p.player_id: p.name for p in players}
    short = {p.player_id: p.short_name for p in players if p.short_name}
    team_names = {t.team_id: t.name for t in store.read("teams") if isinstance(t, Team)}
    parts = []
    # Bellek (Faz 8b): her lig işlendikten sonra yalnız benzerlik özeti tutulur, maç nesneleri
    # bırakılır; lig içi ve ligler arası benzerlik özetlerden (maç yoluyla birebir aynı sonuç).
    digests: dict[str, PoolDigest] = {}
    teams_by_league: dict[str, set[str]] = {}
    for competition_id in leagues:
        league = store.read_all_match_data(competition_id)
        part = league_collections(
            store, competition_id, league, names, short, team_names, args.min_minutes
        )
        print(f"{competition_id}: {len(part['teams'])} takım, {len(part['role_profiles'])} profil")
        parts.append(part)
        digests[competition_id] = PoolDigest.of(league, list(PhaseGroup))
        teams_by_league[competition_id] = teams_of(league)
        del league
    pools: dict[str | None, PoolDigest] = {}
    if args.similar_pool == "all":
        pools[None] = PoolDigest.merge(list(digests.values()))
    else:
        pools.update(digests)
    similar = [
        row
        for league_id, pool in pools.items()
        for row in similarity_rows(
            similar_results_digest(pool, list(PhaseGroup)), names, short, competition_id=league_id
        )
    ]
    other = [
        row
        for league_id, result in other_league_results_digest(
            digests, teams_by_league, list(PhaseGroup)
        )
        for row in similarity_rows([result], names, short, competition_id=league_id)
    ]
    parts.append({"similar": similar, "similar_other_leagues": other})
    parts.append({"sources": source_rows(store, leagues)})
    out = open_result_store(args.backend, results_root=args.results, tenant=args.tenant)
    collections = merge_collections(parts)
    for name, rows in collections.items():
        out.write(name, rows)
    print(
        ", ".join(f"{len(rows)} {name}" for name, rows in collections.items())
        + f" yazıldı ({args.backend}, kiracı {args.tenant}, {len(leagues)} lig)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
