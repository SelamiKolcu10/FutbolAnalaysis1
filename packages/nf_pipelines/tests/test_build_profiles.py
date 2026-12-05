"""build_profiles yardımcıları: takım satırları profil satırlarından, etki satırları
vazgeçilmezlik sonucundan, yedek satırları replacement sonucundan türetilir."""

from pathlib import Path

import pytest

from nf_core import Competition, Provenance, Season
from nf_engines import PhaseGroup
from nf_engines.irreplaceability import IrreplaceabilityResult
from nf_engines.irreplaceability.engine import ObservedImpact, PlayerImpact
from nf_engines.replacement import (
    Candidate,
    ObservedReplacement,
    PlayerReplacement,
    ReplacementResult,
)
from nf_engines.similarity import Scope, ScoredPlayer, SimilarityResult
from nf_pipelines.build_profiles import (
    competition_ids,
    impact_rows,
    league_label,
    merge_collections,
    replacement_rows,
    similarity_rows,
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


def test_team_rows_counts_distinct_players_and_names() -> None:
    profiles = [
        {"team_id": "wyscout:1", "player_id": "p1"},
        {"team_id": "wyscout:1", "player_id": "p1"},  # aynı oyuncu, başka faz grubu
        {"team_id": "wyscout:1", "player_id": "p2"},
        {"team_id": "wyscout:9", "player_id": "p3"},
    ]
    league = {"competition_id": "c", "competition_name": "Lig", "season": "2017/2018"}
    rows = team_rows(profiles, {"wyscout:1": "Arsenal"}, league)
    assert rows == [
        {"team_id": "wyscout:1", "name": "Arsenal", **league, "players": 2},
        # ad bilinmiyorsa kimlik görünür
        {"team_id": "wyscout:9", "name": "wyscout:9", **league, "players": 1},
    ]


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
