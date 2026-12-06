"""Maç sonrası raporu: göstergeler ve takımın kendi sezon dağılımına göre sapma (z).

Betimseldir, tahmin değildir. Sezon tabanı aynı takımın verilen kümedeki **diğer** maçlarıdır
(ortalama, örneklem standart sapması); en az `MIN_BASELINE` maç yoksa z tanımsız. |z| ≥
`NOTABLE_Z` "dikkat çeken" sayılır (6 göstergede rastlantıyla ~%13 olasılıkla en az biri).
docs/plans/2026-12-06-faz7b-mac-sonrasi-rapor.md
"""

import statistics
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence

from pydantic import Field

from nf_core import (
    Action,
    ActionResult,
    ActionType,
    CanonicalModel,
    Capability,
    MatchData,
    Provenance,
)
from nf_engines.common import data_version_of, engines, team_matches
from nf_graph.builders import PASS_TYPES_PUBLIC, build
from nf_graph.metrics import compute

VERSION = "1.0.0"
NAME = "match_report"
MIN_BASELINE = 5
NOTABLE_Z = 1.5
SHOT_TYPES = frozenset({ActionType.SHOT, ActionType.SHOT_PENALTY, ActionType.SHOT_FREEKICK})


class MatchReportRequest(CanonicalModel):
    match_id: str
    team_id: str
    top_n: int = Field(default=3, ge=1)


class TeamIndicator(CanonicalModel):
    key: str
    value: float
    season_mean: float | None
    season_sd: float | None
    z: float | None
    n_matches: int  # sezon tabanındaki diğer maç sayısı


class StandoutPlayer(CanonicalModel):
    player_id: str
    xt: float
    passes: int  # maçta başarılı pas


class MatchReport(CanonicalModel):
    match_id: str
    team_id: str
    opponent_id: str
    home: bool
    goals_for: int | None
    goals_against: int | None
    indicators: tuple[TeamIndicator, ...]
    notable: tuple[str, ...]  # |z| ≥ NOTABLE_Z, gösterge sırasıyla
    standouts: tuple[StandoutPlayer, ...]  # maçta en çok xT
    hub_player_id: str | None  # maç pas ağında PageRank'i en yüksek
    provenance: Provenance


def _passes(md: MatchData, team: str) -> float:
    return float(
        sum(
            a.team_id == team
            and a.action_type in PASS_TYPES_PUBLIC
            and a.result is ActionResult.SUCCESS
            for a in md.actions
        )
    )


def _action_share(md: MatchData, team: str) -> float:
    real = [a for a in md.actions if a.action_type is not ActionType.NON_ACTION]
    return sum(a.team_id == team for a in real) / len(real) if real else 0.0


def _successful_xt(a: Action) -> float:
    """Standart xT: yalnız başarılı hareketler (rol profilindeki `xt_per90` ile aynı tanım;
    ham `Action.xt` başarısız hareketin cezasını da içerir)."""
    return a.xt if a.xt is not None and a.result is ActionResult.SUCCESS else 0.0


def _xt(md: MatchData, team: str) -> float:
    return float(sum(_successful_xt(a) for a in md.actions if a.team_id == team))


def _shots(md: MatchData, team: str) -> float:
    return float(sum(a.team_id == team and a.action_type in SHOT_TYPES for a in md.actions))


def _pass_efficiency(md: MatchData, team: str) -> float:
    g = build("pass_network", [md], team_id=team)
    return float(compute("global_efficiency", g)) if g.edges else 0.0


def _press_chains(md: MatchData, team: str) -> float:
    return build("defensive_chain", [md], team_id=team).total_weight()


INDICATORS: dict[str, Callable[[MatchData, str], float]] = {
    "passes": _passes,
    "action_share": _action_share,
    "xt": _xt,
    "shots": _shots,
    "pass_efficiency": _pass_efficiency,
    "press_chains": _press_chains,
}


def _indicator(key: str, value: float, baseline: Sequence[float]) -> TeamIndicator:
    if len(baseline) < MIN_BASELINE:
        return TeamIndicator(
            key=key, value=value, season_mean=None, season_sd=None, z=None, n_matches=len(baseline)
        )
    mean = statistics.fmean(baseline)
    sd = statistics.stdev(baseline)
    return TeamIndicator(
        key=key,
        value=value,
        season_mean=mean,
        season_sd=sd,
        z=(value - mean) / sd if sd > 0 else None,
        n_matches=len(baseline),
    )


@engines.register(NAME, requires={Capability.EVENTS}, version=VERSION)
def match_report(matches: Sequence[MatchData], request: MatchReportRequest) -> MatchReport:
    target = next((md for md in matches if md.match.match_id == request.match_id), None)
    if target is None:
        raise ValueError(f"maç bulunamadı: {request.match_id}")
    m, team = target.match, request.team_id
    if team not in (m.home_team_id, m.away_team_id):
        raise ValueError(f"takım bu maçta oynamıyor: {team}")
    home = team == m.home_team_id
    others = [md for md in team_matches(matches, team) if md.match.match_id != m.match_id]

    indicators = tuple(
        _indicator(key, fn(target, team), [fn(md, team) for md in others])
        for key, fn in INDICATORS.items()
    )
    notable = tuple(i.key for i in indicators if i.z is not None and abs(i.z) >= NOTABLE_Z)

    xt: dict[str, float] = defaultdict(float)
    passes: Counter[str] = Counter()
    for a in target.actions:
        if a.team_id != team or a.player_id is None:
            continue
        if a.xt is not None and a.result is ActionResult.SUCCESS:
            xt[a.player_id] += a.xt
        if a.action_type in PASS_TYPES_PUBLIC and a.result is ActionResult.SUCCESS:
            passes[a.player_id] += 1
    ranked = sorted(xt, key=lambda p: (-xt[p], p))[: request.top_n]
    network = build("pass_network", [target], team_id=team)
    pagerank: dict[str, float] = compute("pagerank", network) if network.edges else {}
    hub = max(sorted(pagerank), key=lambda p: pagerank[p]) if pagerank else None

    return MatchReport(
        match_id=m.match_id,
        team_id=team,
        opponent_id=m.away_team_id if home else m.home_team_id,
        home=home,
        goals_for=m.home_score if home else m.away_score,
        goals_against=m.away_score if home else m.home_score,
        indicators=indicators,
        notable=notable,
        standouts=tuple(StandoutPlayer(player_id=p, xt=xt[p], passes=passes[p]) for p in ranked),
        hub_player_id=hub,
        provenance=Provenance(
            data_version=data_version_of([target, *others]),
            algorithm=NAME,
            algorithm_version=VERSION,
            params=request.model_dump(mode="json"),
        ),
    )
