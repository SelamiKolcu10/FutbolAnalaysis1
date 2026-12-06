"""Synergy motoru (temel): "Hangi oyuncular birlikte iyi çalışıyor?" — takım içi ikililer.

- paslaşma: iki yöndeki başarılı pas toplamı, ortak sahada kalınan 90 dakika başına;
- üçgen: ikiliyi içeren üçgenlerin yoğunluk toplamı (Onnela), ortak 90 dakika başına;
- skor: iki bileşenin takım içi yüzdelik dilimlerinin ortalaması (0–1).
Savunma (`out_of_possession`, 1.1.0, Faz 7d): ikililer pres zincirinden — iki yöndeki zincir
toplamı ortak 90 dk başına (`press_per90`), skor = takım içi yüzdelik.
"""

from collections.abc import Sequence

from pydantic import Field

from nf_core import CanonicalModel, Capability, MatchData, Provenance
from nf_engines.common import PhaseGroup, data_version_of, engines, phases_of, team_matches
from nf_graph.builders import build, pair_minutes
from nf_graph.metrics.motifs import triangles_of

VERSION = "1.1.0"
NAME = "synergy"


class SynergyRequest(CanonicalModel):
    team_id: str
    phase_group: PhaseGroup = PhaseGroup.IN_POSSESSION
    min_pair_minutes: float = Field(default=270.0, ge=0)


class PairSynergy(CanonicalModel):
    players: tuple[str, str]  # sıralı
    shared_minutes: float
    passes_per90: float
    triangles_per90: float
    press_per90: float = 0.0  # savunma: pres zinciri (A→B + B→A), ortak 90 dk başına
    score: float


class SynergyResult(CanonicalModel):
    team_id: str
    phase_group: PhaseGroup
    pairs: tuple[PairSynergy, ...]  # skora göre azalan
    provenance: Provenance


def _percentiles(values: list[float]) -> list[float]:
    n = len(values)
    return [sum(w <= v for w in values) / n for v in values] if n else []


@engines.register(NAME, requires={Capability.EVENTS, Capability.LINEUPS}, version=VERSION)
def synergy(matches: Sequence[MatchData], request: SynergyRequest) -> SynergyResult:
    team = request.team_id
    own = team_matches(matches, team)
    if request.phase_group is PhaseGroup.OUT_OF_POSSESSION:
        return _defensive(own, request)
    passes = build("pass_network", own, team_id=team, phases=phases_of(request.phase_group))
    shared = pair_minutes(own, team)

    pass_count: dict[tuple[str, str], float] = {}
    for e in passes.edges:
        key = (min(e.source, e.target), max(e.source, e.target))
        pass_count[key] = pass_count.get(key, 0.0) + e.weight
    triangle: dict[tuple[str, str], float] = {}
    for node in passes.node_ids():
        for b, c, intensity in triangles_of(passes, node):
            for x in (b, c):  # her üçgen her köşeden bir kez görülür: yalnızca node < x say
                if node < x:
                    key = (node, x)
                    triangle[key] = triangle.get(key, 0.0) + intensity

    keys = sorted(
        k for k in pass_count if shared.get(k, 0.0) >= max(request.min_pair_minutes, 1e-9)
    )
    per90 = [pass_count[k] * 90.0 / shared[k] for k in keys]
    tri90 = [triangle.get(k, 0.0) * 90.0 / shared[k] for k in keys]
    scores = [(a + b) / 2 for a, b in zip(_percentiles(per90), _percentiles(tri90), strict=True)]
    pairs = sorted(
        (
            PairSynergy(
                players=k, shared_minutes=shared[k], passes_per90=p, triangles_per90=t, score=s
            )
            for k, p, t, s in zip(keys, per90, tri90, scores, strict=True)
        ),
        key=lambda x: (-x.score, x.players),
    )
    return SynergyResult(
        team_id=team,
        phase_group=request.phase_group,
        pairs=tuple(pairs),
        provenance=Provenance(
            data_version=data_version_of(own),
            algorithm=NAME,
            algorithm_version=VERSION,
            params=request.model_dump(mode="json"),
        ),
    )


def _defensive(own: Sequence[MatchData], request: SynergyRequest) -> SynergyResult:
    """Savunma ikilileri: pres zinciri (baskı yapan → topu kazanan), iki yön toplamı."""
    team = request.team_id
    chains = build("defensive_chain", own, team_id=team, phases=phases_of(request.phase_group))
    shared = pair_minutes(own, team)
    count: dict[tuple[str, str], float] = {}
    for e in chains.edges:
        key = (min(e.source, e.target), max(e.source, e.target))
        count[key] = count.get(key, 0.0) + e.weight
    keys = sorted(k for k in count if shared.get(k, 0.0) >= max(request.min_pair_minutes, 1e-9))
    press = [count[k] * 90.0 / shared[k] for k in keys]
    pairs = sorted(
        (
            PairSynergy(
                players=k,
                shared_minutes=shared[k],
                passes_per90=0.0,
                triangles_per90=0.0,
                press_per90=p,
                score=s,
            )
            for k, p, s in zip(keys, press, _percentiles(press), strict=True)
        ),
        key=lambda x: (-x.score, x.players),
    )
    return SynergyResult(
        team_id=team,
        phase_group=request.phase_group,
        pairs=tuple(pairs),
        provenance=Provenance(
            data_version=data_version_of(own),
            algorithm=NAME,
            algorithm_version=VERSION,
            params=request.model_dump(mode="json"),
        ),
    )
