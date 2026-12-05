"""Market motoru: "Adayın geldiği ortam bizimkine ne kadar yakın?"

İki katmanlı kulüp ağı:
- stil katmanı (`club_style`): adayın kulübünün hedef kulübe stil benzerliği (kosinüs) ve bunun
  tüm kulüpler içindeki yüzdelik dilimi;
- transfer katmanı (`club_transfer`): kulüpler arası yönsüz adım sayısı d → 1 / (1 + d)
  (aynı kulüp 1, bağlantı yok 0).
Yakınlık = 0.7 · stil yüzdeliği + 0.3 · transfer yakınlığı. Yaş ve piyasa değeri (kesmeden
önceki son değer) filtreleri burada uygulanır. Bilinmeyen değer filtreyi geçer, gerekçeye yazılır.
"""

from collections.abc import Sequence
from datetime import date

import networkx as nx
from pydantic import Field

from nf_core import (
    CanonicalModel,
    Capability,
    MarketValue,
    MatchData,
    Player,
    Provenance,
    Team,
    Transfer,
)
from nf_engines.common import PhaseGroup, PlayerSummary, data_version_of, engines, phases_of
from nf_engines.market.transfers import observed_transfers
from nf_engines.market.value import latest_values
from nf_graph.builders import build
from nf_graph.builders.club_style import cosine, style_vectors

VERSION = "1.1.0"
NAME = "market"
STYLE_WEIGHT = 0.7


class MarketContext(CanonicalModel):
    """Maç verisi dışındaki pazar girdileri. `transfers` boşsa maçlardan türetilir."""

    players: tuple[Player, ...] = ()
    teams: tuple[Team, ...] = ()  # yalnızca açıklamalardaki adlar için
    transfers: tuple[Transfer, ...] = ()
    values: tuple[MarketValue, ...] = ()


class MarketRequest(CanonicalModel):
    target_team_id: str
    candidate_player_ids: tuple[str, ...]
    as_of: date | None = None  # yaş, değer ve transfer kesmesi; None = bugün sayılmaz, kesme yok
    max_age: float | None = Field(default=None, gt=0)
    max_value_eur: float | None = Field(default=None, gt=0)
    min_value_eur: float | None = Field(default=None, gt=0)


class MarketCandidate(CanonicalModel):
    player_id: str
    team_id: str
    age: float | None
    market_value_eur: float | None
    style_similarity: float
    style_percentile: float
    transfer_proximity: float
    proximity: float
    passes_filters: bool
    reasons: tuple[str, ...]


class MarketResult(CanonicalModel):
    target_team_id: str
    candidates: tuple[MarketCandidate, ...]
    provenance: Provenance


@engines.register(NAME, requires={Capability.EVENTS, Capability.LINEUPS}, version=VERSION)
def market(
    matches: Sequence[MatchData],
    request: MarketRequest,
    *,
    context: MarketContext | None = None,
) -> MarketResult:
    ctx = context or MarketContext()
    target = request.target_team_id
    summary = PlayerSummary(matches)
    unknown = [p for p in request.candidate_player_ids if p not in summary.team]
    if unknown:
        raise ValueError(f"maç verisinde oynamamış aday(lar): {unknown}")

    vectors = style_vectors(
        matches,
        attack_phases=phases_of(PhaseGroup.IN_POSSESSION),
        defence_phases=phases_of(PhaseGroup.OUT_OF_POSSESSION),
    )
    to_target = {t: cosine(vectors[target], v) for t, v in vectors.items() if t != target}
    others = sorted(to_target.values())

    transfers = ctx.transfers or tuple(observed_transfers(matches))
    layer = build("club_transfer", [], transfers=transfers, before=request.as_of)
    hops = (
        nx.single_source_shortest_path_length(layer.undirected().to_networkx(), target)
        if target in layer.node_ids()
        else {}
    )
    births = {p.player_id: p.birth_date for p in ctx.players}
    values = latest_values(ctx.values, request.as_of)

    candidates = []
    for pid in request.candidate_player_ids:
        team = summary.team[pid]
        if team == target:
            style, percentile = 1.0, 1.0
        else:
            style = to_target.get(team, 0.0)
            percentile = sum(s <= style for s in others) / len(others) if others else 0.0
        transfer = 1.0 / (1.0 + hops[team]) if team in hops else 0.0
        reasons = [f"stil yüzdeliği %{100 * percentile:.0f}"]
        if team in hops and team != target:
            reasons.append(f"kulüpler arası transfer bağı ({hops[team]} adım)")

        birth = births.get(pid)
        age = None
        if birth is not None and request.as_of is not None:
            age = (request.as_of - birth).days / 365.25
        value = values.get(pid)
        ok = True
        if request.max_age is not None and age is not None and age > request.max_age:
            ok = False
            reasons.append(f"yaş {age:.0f} > {request.max_age:g} sınırı")
        if request.max_value_eur is not None or request.min_value_eur is not None:
            if value is None:
                reasons.append("piyasa değeri bilinmiyor")
            elif request.max_value_eur is not None and value > request.max_value_eur:
                ok = False
                reasons.append(f"değer {value / 1e6:.1f} M€ > {request.max_value_eur / 1e6:g} M€")
            elif request.min_value_eur is not None and value < request.min_value_eur:
                ok = False
                reasons.append(
                    f"değer {value / 1e6:.1f} M€ < {request.min_value_eur / 1e6:g} M€ alt sınırı"
                )
        candidates.append(
            MarketCandidate(
                player_id=pid,
                team_id=team,
                age=age,
                market_value_eur=value,
                style_similarity=style,
                style_percentile=percentile,
                transfer_proximity=transfer,
                proximity=STYLE_WEIGHT * percentile + (1 - STYLE_WEIGHT) * transfer,
                passes_filters=ok,
                reasons=tuple(reasons),
            )
        )
    return MarketResult(
        target_team_id=target,
        candidates=tuple(candidates),
        provenance=Provenance(
            data_version=data_version_of(matches),
            algorithm=NAME,
            algorithm_version=VERSION,
            params=request.model_dump(mode="json"),
        ),
    )
