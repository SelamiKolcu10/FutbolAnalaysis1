"""build_profiles uçtan uca (sentetik iki lig): tüm koleksiyonlar yazılır; özet yolundan gelen
benzerlik satırları doğrudan maç yoluyla hesaplananla aynıdır (Faz 8b)."""

import json
from datetime import UTC, datetime
from pathlib import Path

from nf_core import (
    Action,
    Appearance,
    Capability,
    Competition,
    Match,
    MatchData,
    Player,
    Season,
    Team,
)
from nf_engines import PhaseGroup
from nf_engines.similarity import SimilarityRequest, similar_players_many
from nf_pipelines.build_profiles import SIMILAR_TOP_N, main, similarity_rows
from nf_storage.canonical import CanonicalParquetStore
from nf_storage.results import ResultParquetStore

ROLES = {"cb": (15.0, 34.0), "cm": (50.0, 34.0), "st": (90.0, 34.0)}


def _match(comp: str, i: int, home: str, away: str) -> MatchData:
    mid = f"{comp}-m{i}"
    actions: list[Action] = []
    poss = 0
    for team in (home, away):
        order = list(ROLES)
        for _ in range(3 + i % 2):
            for k, role in enumerate(order):
                start = ROLES[role]
                end = ROLES[order[(k + 1) % len(order)]]
                actions.append(
                    Action(
                        action_id=len(actions),
                        match_id=mid,
                        period_id=1,
                        time_seconds=3.0 * len(actions),
                        team_id=team,
                        player_id=f"{team}_{role}",
                        action_type="pass",
                        result="success",
                        bodypart="foot",
                        start_x=start[0],
                        start_y=start[1],
                        end_x=end[0],
                        end_y=end[1],
                        phase="build_up",
                        possession_id=poss,
                        xt=0.01,
                    )
                )
            poss += 1
    apps = tuple(
        Appearance(
            match_id=mid,
            team_id=t,
            player_id=f"{t}_{r}",
            is_starter=True,
            minute_in=0,
            minute_out=90,
            position={"cb": "DF", "cm": "MD", "st": "FW"}[r],
        )
        for t in (home, away)
        for r in ROLES
    )
    return MatchData(
        match=Match(
            match_id=mid,
            competition_id=comp,
            season_id="s",
            home_team_id=home,
            away_team_id=away,
            kickoff=datetime(2018, 1, 1 + i, tzinfo=UTC),
            home_score=1,
            away_score=0,
        ),
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=apps,
        actions=tuple(actions),
    )


def _league(comp: str, a: str, b: str) -> list[MatchData]:
    return [_match(comp, i, *((a, b) if i % 2 == 0 else (b, a))) for i in range(12)]


def test_build_profiles_end_to_end_two_leagues(tmp_path: Path) -> None:
    store = CanonicalParquetStore(tmp_path / "c", tenant_id="public")
    leagues = {"en": _league("en", "en1", "en2"), "de": _league("de", "de1", "de2")}
    for comp, ms in leagues.items():
        store.write_match_data(comp, ms)
        store.write("competitions", comp, [Competition(competition_id=comp, name=comp.upper())])
        store.write("seasons", comp, [Season(season_id="s", competition_id=comp, name="2018")])
        teams = sorted({t for md in ms for t in (md.match.home_team_id, md.match.away_team_id)})
        store.write("teams", comp, [Team(team_id=t, name=t.upper()) for t in teams])
        pids = sorted({a.player_id for md in ms for a in md.appearances})
        store.write("players", comp, [Player(player_id=p, name=p) for p in pids])

    results = tmp_path / "r"
    assert main(["--canonical", str(tmp_path / "c"), "--results", str(results)]) == 0
    out = ResultParquetStore(results, tenant_id="public")
    written = {p.stem for p in (results / "public").glob("*.parquet")}
    assert {
        "role_profiles",
        "teams",
        "impacts",
        "replacements",
        "match_reports",
        "similar",
        "similar_other_leagues",
        "sources",
    } <= written
    assert len(out.read("match_reports")) == 2 * 24

    # özet yolundan gelen lig içi benzerlik = doğrudan maç yolu
    names = {
        a.player_id: a.player_id for ms in leagues.values() for md in ms for a in md.appearances
    }
    expected = []
    for comp in sorted(leagues):
        pool = leagues[comp]
        players = sorted(names)
        for group in PhaseGroup:
            requests = [
                SimilarityRequest(query_player_id=p, phase_group=group, top_n=SIMILAR_TOP_N)
                for p in players
                if any(p in {a.player_id for a in md.appearances} for md in pool)
            ]
            found = similar_players_many(pool, requests)
            expected += similarity_rows(list(found.values()), names, {}, competition_id=comp)

    def norm(rows: list[dict[str, object]]) -> list[str]:
        return sorted(json.dumps(r, sort_keys=True, default=str) for r in rows)

    assert expected and norm(out.read("similar")) == norm(expected)
    assert len(out.read("similar_other_leagues")) > 0
