"""Benzerlik motoru: her yöntem rol ikizini (karşı takımda aynı rol) ilk sırada bulmalı."""

import numpy as np
import pytest

from nf_core import MatchData
from nf_engines import PhaseGroup, engines
from nf_engines.similarity import (
    SampleSpace,
    Scope,
    SimilarityRequest,
    methods,
    similar_players,
    similarity_matrix,
)

ROLES = ["cb", "lb", "cm", "st"]
METHODS = ["simrank", "ppr", "stats_vector", "netmf"]


def test_registered() -> None:
    assert "similarity" in engines.names()
    assert set(METHODS) <= set(methods.names())


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("group", [PhaseGroup.IN_POSSESSION, PhaseGroup.OUT_OF_POSSESSION])
def test_each_method_finds_role_twin(
    role_league: list[MatchData], method: str, group: PhaseGroup
) -> None:
    for role in ROLES:
        req = SimilarityRequest(
            query_player_id=f"a_{role}", method=method, phase_group=group, min_minutes=0
        )
        result = similar_players(role_league, req)
        assert result.ranking[0].player_id == f"b_{role}", (method, group, role, result.ranking)
        assert result.ranking[0].team_id == "tb"
        assert all(r.player_id != f"a_{role}" for r in result.ranking)


def test_squad_scope_and_provenance(role_league: list[MatchData]) -> None:
    req = SimilarityRequest(query_player_id="a_cm", scope=Scope.SQUAD, min_minutes=0)
    result = similar_players(role_league, req)
    assert {r.team_id for r in result.ranking} == {"ta"}
    assert len(result.ranking) == 3
    assert result.provenance.algorithm == "similarity/simrank"


def test_ineligible_query_rejected(role_league: list[MatchData]) -> None:
    with pytest.raises(ValueError, match="uygun değil"):
        similar_players(role_league, SimilarityRequest(query_player_id="a_cm", min_minutes=500))


def test_goalkeepers_excluded_by_default(role_league: list[MatchData]) -> None:
    space = SampleSpace({"": role_league}, PhaseGroup.IN_POSSESSION)
    assert len(space.keys) == 8
    md = role_league[0]
    gk_league = [
        md.model_copy(
            update={
                "appearances": tuple(
                    a.model_copy(update={"position": "GK"}) if a.player_id == "a_cb" else a
                    for a in md.appearances
                )
            }
        )
    ]
    assert "a_cb" not in SampleSpace({"": gk_league}, PhaseGroup.IN_POSSESSION).keys


def test_two_groups_share_zone_nodes(role_league: list[MatchData]) -> None:
    space = SampleSpace({"h1": role_league[:1], "h2": role_league[1:]}, PhaseGroup.IN_POSSESSION)
    assert "a_cm@h1" in space.keys and "a_cm@h2" in space.keys
    zones = [n for n in space.graph.nodes if n.kind == "zone"]
    assert all(":" in z.node_id for z in zones)  # bölge:ilişki
    sim = similarity_matrix(space, "simrank")
    i, j = space.index["a_cm@h1"], space.index["a_cm@h2"]
    others = [space.index[k] for k in space.keys_in("h2") if not k.endswith("_cm@h2")]
    assert sim[i, j] > max(sim[i, o] for o in others)
    assert np.allclose(sim, sim.T)


def test_many_matches_single_queries(role_league: list[MatchData]) -> None:
    from nf_engines.similarity import SimilarityRequest, similar_players, similar_players_many

    reqs = [SimilarityRequest(query_player_id=q, min_minutes=0) for q in ("a_cb", "b_st", "zzz")]
    many = similar_players_many(role_league, reqs)
    assert set(many) == {"a_cb", "b_st"}  # uygun olmayan sorgu atlanır
    assert many["a_cb"] == similar_players(role_league, reqs[0])
    with pytest.raises(ValueError, match="aynı"):
        similar_players_many(role_league, [reqs[0], reqs[1].model_copy(update={"method": "ppr"})])


def test_digest_space_equals_match_space(role_league: list[MatchData]) -> None:
    from nf_engines.similarity import (
        PoolDigest,
        SimilarityRequest,
        similar_players_many,
        similar_players_many_digest,
    )

    # iki "lig" özeti birleştirilince tek havuzla aynı uzay ve aynı sonuçlar
    digest = PoolDigest.merge([PoolDigest.of(role_league[:1]), PoolDigest.of(role_league[1:])])
    for group in PhaseGroup:
        direct = SampleSpace({"": role_league}, group)
        via = SampleSpace.from_digest(digest, group)
        assert via.keys == direct.keys and via.team_of == direct.team_of
        assert via.minutes_of == direct.minutes_of
        assert via.graph.edges == direct.graph.edges
        requests = [
            SimilarityRequest(query_player_id=p, phase_group=group)
            for p in sorted(direct.player_of.values())
        ]
        assert similar_players_many_digest(digest, requests) == similar_players_many(
            role_league, requests
        )


def test_digest_space_has_no_stats_features(role_league: list[MatchData]) -> None:
    from nf_engines.similarity import PoolDigest

    space = SampleSpace.from_digest(PoolDigest.of(role_league), PhaseGroup.IN_POSSESSION)
    with pytest.raises(ValueError, match="özet"):
        _ = space.features
