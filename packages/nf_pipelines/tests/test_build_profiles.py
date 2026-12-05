"""build_profiles yardımcıları: takım satırları profil satırlarından, etki satırları
vazgeçilmezlik sonucundan, yedek satırları replacement sonucundan türetilir."""

from nf_core import Provenance
from nf_engines import PhaseGroup
from nf_engines.irreplaceability import IrreplaceabilityResult
from nf_engines.irreplaceability.engine import ObservedImpact, PlayerImpact
from nf_engines.replacement import (
    Candidate,
    ObservedReplacement,
    PlayerReplacement,
    ReplacementResult,
)
from nf_pipelines.build_profiles import impact_rows, replacement_rows, team_rows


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
