"""build_profiles yardımcıları: takım satırları profil satırlarından, etki satırları
vazgeçilmezlik sonucundan, yedek satırları replacement sonucundan türetilir."""

from pathlib import Path

import pytest

from nf_adapters.wyscout.team_identity import identity_for
from nf_core import Appearance, Capability, Competition, Match, MatchData, Provenance, Season
from nf_engines import PhaseGroup
from nf_engines.irreplaceability import IrreplaceabilityResult
from nf_engines.irreplaceability.engine import ObservedImpact, PlayerImpact
from nf_engines.replacement import (
    Candidate,
    ObservedReplacement,
    PlayerReplacement,
    ReplacementResult,
)
from nf_engines.similarity import (
    PoolDigest,
    Scope,
    ScoredPlayer,
    SimilarityRequest,
    SimilarityResult,
)
from nf_pipelines import build_profiles
from nf_pipelines.build_profiles import (
    competition_ids,
    impact_rows,
    league_label,
    merge_collections,
    other_league_ranking,
    other_league_results,
    replacement_rows,
    similarity_rows,
    source_rows,
    team_rows,
)
from nf_storage.canonical import CanonicalParquetStore


def test_impact_rows_flatten_result_with_names_and_baseline() -> None:
    result = IrreplaceabilityResult(
        team_id="t1",
        phase_group=PhaseGroup.IN_POSSESSION,
        metrics=("pass_volume",),
        baseline={"pass_volume": 400.0},
        players=(
            PlayerImpact(
                player_id="h",
                simulated={"pass_volume": 0.4},
                observed=ObservedImpact(n_absent=3, n_present=7, effect={"pass_volume": 0.2}),
            ),
            PlayerImpact(player_id="x", simulated={"pass_volume": 0.05}, observed=None),
        ),
        provenance=Provenance(
            data_version="dv", algorithm="irreplaceability", algorithm_version="1.0.0", params={}
        ),
    )
    rows = impact_rows([result], names={"h": "Hub Oyuncu"}, short_names={"h": "H. Oyuncu"})
    assert rows[0] == {
        "team_id": "t1",
        "phase_group": "in_possession",
        "network": "pass_network",
        "player_id": "h",
        "player_name": "Hub Oyuncu",
        "player_short_name": "H. Oyuncu",
        "simulated": {"pass_volume": 0.4},
        "observed": {"n_absent": 3, "n_present": 7, "effect": {"pass_volume": 0.2}},
        "baseline": {"pass_volume": 400.0},
        "data_version": "dv",
        "algorithm_version": "1.0.0",
        "provenance_key": result.provenance.cache_key(),
    }
    # ad bilinmiyorsa kimlik; gözlenen etki tanımsızsa None
    assert rows[1]["player_name"] == "x" and rows[1]["player_short_name"] is None
    assert rows[1]["observed"] is None


def test_team_impacts_add_defensive_chain_volume_only() -> None:
    from nf_pipelines.build_profiles import DEFENSIVE_IMPACT, team_impact_requests

    requests = team_impact_requests("t1")
    assert [(r.network, r.phase_group) for r in requests] == [
        ("pass_network", PhaseGroup.IN_POSSESSION),
        ("defensive_chain", PhaseGroup.OUT_OF_POSSESSION),
    ]
    assert requests[1].metrics == ("pass_volume",) == DEFENSIVE_IMPACT.metrics


def test_team_rows_counts_distinct_players_and_names() -> None:
    profiles = [
        {"team_id": "wyscout:1", "player_id": "p1"},
        {"team_id": "wyscout:1", "player_id": "p1"},  # aynı oyuncu, başka faz grubu
        {"team_id": "wyscout:1", "player_id": "p2"},
        {"team_id": "wyscout:9", "player_id": "p3"},
    ]
    league = {"competition_id": "c", "competition_name": "Lig", "season": "2017/2018"}
    rows = team_rows(profiles, {"wyscout:1": "Arsenal"}, league)
    ars = identity_for("wyscout:1", "Arsenal").model_dump()
    unknown = identity_for("wyscout:9", "wyscout:9").model_dump()
    assert rows == [
        {"team_id": "wyscout:1", "name": "Arsenal", **league, "players": 2, **ars},
        # ad bilinmiyorsa kimlik görünür
        {"team_id": "wyscout:9", "name": "wyscout:9", **league, "players": 1, **unknown},
    ]
    assert rows[0]["code"] and rows[0]["primary_color"].startswith("#")


def test_replacement_rows_name_candidates_and_observed() -> None:
    result = ReplacementResult(
        team_id="t1",
        players=(
            PlayerReplacement(
                player_id="h",
                position="MD",
                likely=(
                    Candidate(player_id="e", position="MD", minutes=130.0),
                    Candidate(player_id="f", position="FW", minutes=160.0),
                ),
                observed=(ObservedReplacement(player_id="e", matches=2),),
                ambiguous=1,
            ),
        ),
        provenance=Provenance(
            data_version="dv", algorithm="replacement", algorithm_version="1.0.0", params={}
        ),
    )
    rows = replacement_rows([result], names={"e": "Eli Ek"}, short_names={"e": "E. Ek"})
    assert rows == [
        {
            "team_id": "t1",
            "player_id": "h",
            "position": "MD",
            "likely": [
                {
                    "player_id": "e",
                    "player_name": "Eli Ek",
                    "player_short_name": "E. Ek",
                    "position": "MD",
                    "minutes": 130.0,
                },
                {
                    "player_id": "f",
                    "player_name": "f",
                    "player_short_name": None,
                    "position": "FW",
                    "minutes": 160.0,
                },
            ],
            "observed": [
                {
                    "player_id": "e",
                    "player_name": "Eli Ek",
                    "player_short_name": "E. Ek",
                    "matches": 2,
                }
            ],
            "ambiguous": 1,
            "data_version": "dv",
            "algorithm_version": "1.0.0",
            "provenance_key": result.provenance.cache_key(),
        }
    ]


def _league_store(tmp_path: Path) -> CanonicalParquetStore:
    store = CanonicalParquetStore(tmp_path, tenant_id="public")
    for comp, country, season in [("c:2", "Germany", "s:2"), ("c:1", "England", "s:1")]:
        store.write(
            "competitions",
            comp,
            [Competition(competition_id=comp, name=f"{country} first", country=country)],
        )
        store.write(
            "seasons", comp, [Season(season_id=season, competition_id=comp, name="2017/2018")]
        )
    return store


def test_league_label_includes_country(tmp_path: Path) -> None:
    label = league_label(_league_store(tmp_path), "c:2")
    assert label == {
        "competition_id": "c:2",
        "competition_name": "Germany first",
        "country": "Germany",
        "season": "2017/2018",
    }


def test_competition_ids_default_to_all_leagues_sorted(tmp_path: Path) -> None:
    store = _league_store(tmp_path)
    assert competition_ids(store, None) == ["c:1", "c:2"]
    assert competition_ids(store, ["c:2"]) == ["c:2"]


def test_competition_ids_reject_unknown_league(tmp_path: Path) -> None:
    # bilinmeyen lig boş koleksiyon yazıp mevcut sonuçları silmemeli
    with pytest.raises(ValueError, match="c:9"):
        competition_ids(_league_store(tmp_path), ["c:1", "c:9"])


def test_merge_collections_concatenates_leagues_in_order() -> None:
    a = {"teams": [{"team_id": "t1"}], "impacts": [{"i": 1}]}
    b = {"teams": [{"team_id": "t2"}], "impacts": []}
    assert merge_collections([a, b]) == {
        "teams": [{"team_id": "t1"}, {"team_id": "t2"}],
        "impacts": [{"i": 1}],
    }


def test_similarity_rows_name_ranking_with_rank_and_provenance() -> None:
    prov = Provenance(data_version="dv", algorithm="similarity/simrank", algorithm_version="1.0.0")
    result = SimilarityResult(
        query_player_id="p1",
        method="simrank",
        phase_group=PhaseGroup.IN_POSSESSION,
        scope=Scope.LEAGUE,
        ranking=(
            ScoredPlayer(player_id="p7", team_id="t2", score=0.98),
            ScoredPlayer(player_id="p9", team_id="t3", score=0.97),
        ),
        provenance=prov,
    )
    rows = similarity_rows(
        [result], {"p1": "Bir", "p7": "Yedi"}, {"p7": "Y. Yedi"}, competition_id="c:1"
    )
    assert rows == [
        {
            "player_id": "p1",
            # havuzun ligi: ligler arası transfer yapan oyuncu iki ligde ayrı satır alır
            "competition_id": "c:1",
            "phase_group": "in_possession",
            "method": "simrank",
            "ranking": [
                {
                    "rank": 1,
                    "player_id": "p7",
                    "team_id": "t2",
                    "player_name": "Yedi",
                    "player_short_name": "Y. Yedi",
                    "score": 0.98,
                },
                # ad bilinmiyorsa kimlik görünür
                {
                    "rank": 2,
                    "player_id": "p9",
                    "team_id": "t3",
                    "player_name": "p9",
                    "player_short_name": None,
                    "score": 0.97,
                },
            ],
            "data_version": "dv",
            "algorithm_version": "1.0.0",
            "provenance_key": prov.cache_key(),
        }
    ]


def _ranked(query: str, *entries: tuple[str, str]) -> SimilarityResult:
    return SimilarityResult(
        query_player_id=query,
        method="simrank",
        phase_group=PhaseGroup.IN_POSSESSION,
        scope=Scope.LEAGUE,
        ranking=tuple(
            ScoredPlayer(player_id=p, team_id=t, score=1.0 - i / 100)
            for i, (p, t) in enumerate(entries)
        ),
        provenance=Provenance(
            data_version="dv",
            algorithm="similarity/simrank",
            algorithm_version="1.0.0",
            params={"top_n": 600},
        ),
    )


def test_other_league_ranking_drops_own_league_keeps_order_and_truncates() -> None:
    result = _ranked("p1", ("a", "en1"), ("b", "de1"), ("c", "en2"), ("d", "es1"), ("e", "de2"))
    league_of = {"en1": "en", "en2": "en", "de1": "de", "de2": "de", "es1": "es"}
    out = other_league_ranking(result, league_of, "en", top_n=2)
    assert out.query_player_id == "p1"
    assert [s.player_id for s in out.ranking] == ["b", "d"]
    # provenance hangi ligin dışlandığını ve gerçek uzunluğu taşır
    assert out.provenance.params["exclude_competition_id"] == "en"
    assert out.provenance.params["top_n"] == 2
    assert out.provenance.cache_key() != result.provenance.cache_key()


def _skeleton(match_id: str, competition: str, players: dict[str, str]) -> MatchData:
    """Yalnız diziliş: oyuncu → takım (iki takım)."""
    home, away = sorted(set(players.values()))
    return MatchData(
        match=Match(
            match_id=match_id,
            competition_id=competition,
            season_id="s",
            home_team_id=home,
            away_team_id=away,
        ),
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=tuple(
            Appearance(
                match_id=match_id,
                team_id=t,
                player_id=p,
                is_starter=True,
                minute_in=0,
                minute_out=90,
                position="MD",
            )
            for p, t in players.items()
        ),
    )


def test_other_league_results_pool_all_leagues_row_per_played_league(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # x sezon içinde en1 (en) → de1 (de) geçti; z yalnız en, y yalnız de, w yalnız es
    leagues = {
        "en": [_skeleton("m1", "en", {"x": "en1", "z": "en2"})],
        "de": [_skeleton("m2", "de", {"x": "de1", "y": "de2"})],
        "es": [_skeleton("m3", "es", {"w": "es1", "v": "es2"})],
    }
    ranked = {
        "x": _ranked("x", ("z", "en2"), ("y", "de2"), ("w", "es1")),
        "z": _ranked("z", ("x", "de1"), ("y", "de2"), ("w", "es1")),
    }
    pools: list[int] = []

    def fake_many(
        digest: PoolDigest, requests: list[SimilarityRequest]
    ) -> dict[str, SimilarityResult]:
        pools.append(len(digest.match_ids))
        return {
            r.query_player_id: ranked[r.query_player_id]
            for r in requests
            if r.query_player_id in ranked
        }

    monkeypatch.setattr(build_profiles, "similar_players_many_digest", fake_many)
    out = other_league_results(leagues, [PhaseGroup.IN_POSSESSION], top_n=10)
    assert pools == [3]  # tek birleşik havuz
    assert [(c, r.query_player_id, [s.player_id for s in r.ranking]) for c, r in out] == [
        ("de", "x", ["z", "w"]),  # Dortmund sayfasından bakınca: de dışı
        ("en", "x", ["y", "w"]),  # Arsenal sayfasından bakınca: en dışı
        ("en", "z", ["x", "y", "w"]),  # x'in takımı de1 → diğer lig adayı
    ]


def test_other_league_results_empty_for_single_league() -> None:
    leagues = {"en": [_skeleton("m1", "en", {"x": "en1", "z": "en2"})]}
    assert other_league_results(leagues, list(PhaseGroup)) == []


def test_source_rows_keep_processed_leagues_and_flag_untagged(tmp_path: Path) -> None:
    from nf_core import DataLicense, DatasetRecord

    lic = DataLicense(
        license_id="CC-BY-4.0", name="CC BY", commercial_use=True, redistribution=True
    )
    store = _league_store(tmp_path)
    store.write(
        "datasets",
        "p1",
        [
            DatasetRecord.of(lic, dataset_id="w:c1", source="w", competition_id="c:1"),
            DatasetRecord.of(lic, dataset_id="w:c3", source="w", competition_id="c:3"),
        ],
    )
    rows = source_rows(store, ["c:1", "c:2"])
    assert [r["dataset_id"] for r in rows] == ["w:c1", "unknown:c:2"]
    assert rows[0]["license_id"] == "CC-BY-4.0"
    # etiketsiz lig serbest sayılmaz
    assert rows[1]["license_id"] == "unknown"
    assert rows[1]["commercial_use"] is False
    assert rows[1]["competition_id"] == "c:2"


def test_match_report_rows_flatten_with_names_and_kickoff() -> None:
    from datetime import UTC, datetime

    from nf_core import Match
    from nf_engines.match_report import MatchReport, StandoutPlayer, TeamIndicator
    from nf_pipelines.build_profiles import match_report_rows

    report = MatchReport(
        match_id="m1",
        team_id="t1",
        opponent_id="t2",
        home=True,
        goals_for=2,
        goals_against=1,
        indicators=(
            TeamIndicator(
                key="passes", value=500.0, season_mean=450.0, season_sd=50.0, z=1.0, n_matches=37
            ),
        ),
        notable=(),
        standouts=(StandoutPlayer(player_id="p1", xt=0.3, passes=40),),
        hub_player_id="p1",
        provenance=Provenance(
            data_version="dv", algorithm="match_report", algorithm_version="1.0.0", params={}
        ),
    )
    match = Match(
        match_id="m1",
        competition_id="c",
        season_id="s",
        home_team_id="t1",
        away_team_id="t2",
        kickoff=datetime(2018, 5, 13, 14, 0, tzinfo=UTC),
    )
    (row,) = match_report_rows(
        [report],
        {"m1": match},
        {"p1": "Mo Salah"},
        {"p1": "M. Salah"},
        {"t1": "Liverpool", "t2": "Brighton"},
    )
    assert row["team_name"] == "Liverpool" and row["opponent_name"] == "Brighton"
    assert row["kickoff"] == "2018-05-13T14:00:00+00:00" and row["competition_id"] == "c"
    assert row["indicators"][0] == {
        "key": "passes",
        "value": 500.0,
        "season_mean": 450.0,
        "season_sd": 50.0,
        "z": 1.0,
        "n_matches": 37,
    }
    assert row["standouts"] == [
        {
            "player_id": "p1",
            "player_name": "Mo Salah",
            "player_short_name": "M. Salah",
            "xt": 0.3,
            "passes": 40,
        }
    ]
    assert row["hub_player_name"] == "Mo Salah" and row["notable"] == []
    assert row["windows"] == []
