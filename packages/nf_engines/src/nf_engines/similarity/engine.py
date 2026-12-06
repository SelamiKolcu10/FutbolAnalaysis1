"""Similarity motoru: "Ona en çok kim benziyor?" — faz grubuna göre, kadro içi veya lig çapı."""

from collections.abc import Sequence
from enum import StrEnum

import numpy as np
from pydantic import Field, JsonValue

from nf_core import DEFAULT_GRID, CanonicalModel, Capability, MatchData, PitchGrid, Provenance
from nf_engines.common import PhaseGroup, data_version_of, data_version_of_ids, engines
from nf_engines.similarity.methods import methods, similarity_matrix
from nf_engines.similarity.space import PoolDigest, SampleSpace

VERSION = "1.0.0"
NAME = "similarity"


class Scope(StrEnum):
    LEAGUE = "league"  # tüm ligdeki uygun oyuncular
    SQUAD = "squad"  # yalnızca sorgu oyuncusunun takımı


class SimilarityRequest(CanonicalModel):
    query_player_id: str
    method: str = "simrank"
    phase_group: PhaseGroup = PhaseGroup.IN_POSSESSION
    scope: Scope = Scope.LEAGUE
    min_minutes: float = Field(default=900.0, ge=0)
    exclude_goalkeepers: bool = True
    top_n: int = Field(default=20, ge=1)
    grid: PitchGrid = DEFAULT_GRID
    params: dict[str, JsonValue] = Field(default_factory=dict)  # yönteme özgü


class ScoredPlayer(CanonicalModel):
    player_id: str
    team_id: str
    score: float


class SimilarityResult(CanonicalModel):
    query_player_id: str
    method: str
    phase_group: PhaseGroup
    scope: Scope
    ranking: tuple[ScoredPlayer, ...]
    provenance: Provenance


def _space(matches: Sequence[MatchData], request: SimilarityRequest) -> SampleSpace:
    return SampleSpace(
        {"": matches},
        request.phase_group,
        min_minutes=request.min_minutes,
        exclude_goalkeepers=request.exclude_goalkeepers,
        grid=request.grid,
    )


def _result(
    data_version: str,
    request: SimilarityRequest,
    space: SampleSpace,
    sim: np.ndarray,  # type: ignore[type-arg]
) -> SimilarityResult:
    query = request.query_player_id
    if query not in space.index:
        raise ValueError(
            f"oyuncu '{query}' uygun değil (≥ {request.min_minutes:g} dk, kaleci hariç olmalı)"
        )
    row = sim[space.index[query]]
    candidates = [
        k
        for k in space.keys
        if k != query
        and (request.scope is Scope.LEAGUE or space.team_of[k] == space.team_of[query])
    ]
    candidates.sort(key=lambda k: (-row[space.index[k]], k))
    ranking = tuple(
        ScoredPlayer(player_id=k, team_id=space.team_of[k], score=float(row[space.index[k]]))
        for k in candidates[: request.top_n]
    )
    return SimilarityResult(
        query_player_id=query,
        method=request.method,
        phase_group=request.phase_group,
        scope=request.scope,
        ranking=ranking,
        provenance=Provenance(
            data_version=data_version,
            algorithm=f"{NAME}/{request.method}",
            algorithm_version=f"{VERSION}+{methods.get(request.method).version}",
            params=request.model_dump(mode="json"),
        ),
    )


@engines.register(NAME, requires={Capability.EVENTS, Capability.LINEUPS}, version=VERSION)
def similar_players(matches: Sequence[MatchData], request: SimilarityRequest) -> SimilarityResult:
    space = _space(matches, request)
    return _result(
        data_version_of(matches),
        request,
        space,
        similarity_matrix(space, request.method, **request.params),
    )


_SHARED = ("method", "phase_group", "min_minutes", "exclude_goalkeepers", "grid", "params")


def similar_players_many(
    matches: Sequence[MatchData], requests: Sequence[SimilarityRequest]
) -> dict[str, SimilarityResult]:
    """Aynı ayarlı çok sorgu: örneklem uzayı ve benzerlik matrisi bir kez hesaplanır.
    Uygun olmayan sorgu sonuçta yer almaz."""
    if not requests:
        return {}
    _check_shared(requests)
    return _many(_space(matches, requests[0]), requests, data_version_of(matches))


def similar_players_many_digest(
    digest: PoolDigest, requests: Sequence[SimilarityRequest]
) -> dict[str, SimilarityResult]:
    """`similar_players_many` ile aynı sonuç, maç nesneleri yerine lig özetinden (Faz 8b)."""
    if not requests:
        return {}
    _check_shared(requests)
    first = requests[0]
    if first.grid != digest.grid:
        raise ValueError("istek ızgarası özetin ızgarasından farklı")
    space = SampleSpace.from_digest(
        digest,
        first.phase_group,
        min_minutes=first.min_minutes,
        exclude_goalkeepers=first.exclude_goalkeepers,
    )
    return _many(space, requests, data_version_of_ids(digest.match_ids))


def _check_shared(requests: Sequence[SimilarityRequest]) -> None:
    first = requests[0]
    if any(getattr(r, f) != getattr(first, f) for r in requests for f in _SHARED):
        raise ValueError(f"toplu benzerlikte {_SHARED} alanları tüm isteklerde aynı olmalı")


def _many(
    space: SampleSpace, requests: Sequence[SimilarityRequest], data_version: str
) -> dict[str, SimilarityResult]:
    first = requests[0]
    sim = similarity_matrix(space, first.method, **first.params)
    return {
        r.query_player_id: _result(data_version, r, space, sim)
        for r in requests
        if r.query_player_id in space.index
    }
