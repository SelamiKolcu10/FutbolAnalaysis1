"""Irreplaceability motoru: "Giderse ne bozulur?" — simüle ve gözlenen etki yan yana.

- Ağ: `pass_network` (varsayılan, hücum yapısı) veya `defensive_chain` (pres zinciri; savunma
  vazgeçilmezliği, Faz 6g).
- Simüle: oyuncu, takımın faz grubu ağından (sezon) çıkarılır; takım metriğinin göreli
  düşüşü (M(G) − M(G − oyuncu)) / M(G).
- Gözlenen: takımın maç başı metriği için OLS `y = a + b·yok + c·iç_saha + d·rakip_gücü`;
  etki = −b / ortalama(y) (pozitif = oyuncu yokken düşüş). Rakip gücü = rakibin girdi
  maçlarındaki maç başı gol farkı. Yeterli yok/var maçı yoksa gözlenen etki tanımsızdır (None).
"""

from collections.abc import Callable, Sequence
from typing import Literal

import numpy as np
from pydantic import Field, field_validator

from nf_core import CanonicalModel, Capability, MatchData, Provenance
from nf_engines.common import PhaseGroup, data_version_of, engines, phases_of, team_matches
from nf_engines.irreplaceability.availability import Status, availability, regulars
from nf_graph.builders import build
from nf_graph.graph import Graph
from nf_graph.metrics import compute
from nf_graph.transforms import remove_nodes

VERSION = "1.1.0"
NAME = "irreplaceability"


def _pass_volume(graph: Graph) -> float:
    return graph.total_weight()


def _metric(name: str) -> Callable[[Graph], float]:
    def fn(graph: Graph) -> float:
        return float(compute(name, graph)) if graph.edges else 0.0

    return fn


TEAM_METRICS: dict[str, Callable[[Graph], float]] = {
    "pass_volume": _pass_volume,  # başarılı pas sayısı (ağ toplam ağırlığı)
    "global_efficiency": _metric("global_efficiency"),
    "clustering": _metric("clustering"),
    "algebraic_connectivity": _metric("algebraic_connectivity"),
}


# Yokluğu simüle edilen takım ağı. Pres zincirinde fazlar pres aksiyonuna uygulanır.
Network = Literal["pass_network", "defensive_chain"]


class IrreplaceabilityRequest(CanonicalModel):
    team_id: str
    network: Network = "pass_network"
    phase_group: PhaseGroup = PhaseGroup.IN_POSSESSION
    metrics: tuple[str, ...] = tuple(TEAM_METRICS)
    min_share: float = Field(default=0.5, ge=0, le=1)  # düzenli oyuncu: maçların bu kadarı
    min_minutes: float = Field(default=900.0, ge=0)
    present_min_minutes: int = Field(default=60, ge=0)
    min_matches: int = Field(default=3, ge=1)  # gözlenen etki için en az yok ve var maçı

    @field_validator("metrics")
    @classmethod
    def _known(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        unknown = [m for m in value if m not in TEAM_METRICS]
        if unknown:
            raise ValueError(f"bilinmeyen takım metriği: {unknown} ({sorted(TEAM_METRICS)})")
        return value


class ObservedImpact(CanonicalModel):
    n_absent: int
    n_present: int
    effect: dict[str, float]  # metrik → göreli düşüş (kontrollü)


class PlayerImpact(CanonicalModel):
    player_id: str
    simulated: dict[str, float]  # metrik → göreli düşüş
    observed: ObservedImpact | None


class IrreplaceabilityResult(CanonicalModel):
    team_id: str
    network: Network = "pass_network"
    phase_group: PhaseGroup
    metrics: tuple[str, ...]
    baseline: dict[str, float]  # sezon ağında metrik değerleri
    players: tuple[PlayerImpact, ...]
    provenance: Provenance


def opponent_strength(matches: Sequence[MatchData]) -> dict[str, float]:
    """Takım → maç başı gol farkı (skoru bilinen maçlar üzerinden)."""
    diff: dict[str, float] = {}
    games: dict[str, int] = {}
    for md in matches:
        m = md.match
        if m.home_score is None or m.away_score is None:
            continue
        for team, d in (
            (m.home_team_id, m.home_score - m.away_score),
            (m.away_team_id, m.away_score - m.home_score),
        ):
            diff[team] = diff.get(team, 0.0) + d
            games[team] = games.get(team, 0) + 1
    return {t: diff[t] / games[t] for t in diff}


def _relative_drop(before: float, after: float) -> float:
    return (before - after) / before if before else 0.0


@engines.register(NAME, requires={Capability.EVENTS, Capability.LINEUPS}, version=VERSION)
def irreplaceability(
    matches: Sequence[MatchData], request: IrreplaceabilityRequest
) -> IrreplaceabilityResult:
    team = request.team_id
    own = team_matches(matches, team)
    phases = phases_of(request.phase_group)
    fns = {name: TEAM_METRICS[name] for name in request.metrics}

    season = build(request.network, own, team_id=team, phases=phases)
    baseline = {name: fn(season) for name, fn in fns.items()}

    strength = opponent_strength(matches)
    per_match: dict[str, dict[str, float]] = {}
    controls: dict[str, tuple[float, float]] = {}
    for md in own:
        g = build(request.network, [md], team_id=team, phases=phases)
        per_match[md.match.match_id] = {name: fn(g) for name, fn in fns.items()}
        home = md.match.home_team_id == team
        opponent = md.match.away_team_id if home else md.match.home_team_id
        controls[md.match.match_id] = (1.0 if home else 0.0, strength.get(opponent, 0.0))

    players = []
    present_nodes = set(season.node_ids())
    for pid in regulars(own, team, min_share=request.min_share, min_minutes=request.min_minutes):
        if pid in present_nodes:
            without = remove_nodes(season, [pid])
            simulated = {n: _relative_drop(baseline[n], fn(without)) for n, fn in fns.items()}
        else:
            simulated = dict.fromkeys(fns, 0.0)
        status = availability(own, team, pid, present_min_minutes=request.present_min_minutes)
        rows = [(mid, s is Status.ABSENT) for mid, s in status.items() if s is not Status.PARTIAL]
        n_absent = sum(absent for _, absent in rows)
        n_present = len(rows) - n_absent
        observed = None
        if n_absent >= request.min_matches and n_present >= request.min_matches:
            x = np.array([[1.0, float(a), *controls[mid]] for mid, a in rows])
            effect = {}
            for name in fns:
                y = np.array([per_match[mid][name] for mid, _ in rows])
                coef = np.linalg.lstsq(x, y, rcond=None)[0]
                mean = float(y.mean())
                effect[name] = float(-coef[1] / mean) if mean else 0.0
            observed = ObservedImpact(n_absent=n_absent, n_present=n_present, effect=effect)
        players.append(PlayerImpact(player_id=pid, simulated=simulated, observed=observed))

    return IrreplaceabilityResult(
        team_id=team,
        network=request.network,
        phase_group=request.phase_group,
        metrics=request.metrics,
        baseline=baseline,
        players=tuple(players),
        provenance=Provenance(
            data_version=data_version_of(own),
            algorithm=NAME,
            algorithm_version=VERSION,
            params=request.model_dump(mode="json"),
        ),
    )
