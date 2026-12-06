"""Maç sonrası raporu: göstergeler ve takımın kendi sezon dağılımına göre sapma (z).

Betimseldir, tahmin değildir. Sezon tabanı aynı takımın verilen kümedeki **diğer** maçlarıdır
(ortalama, örneklem standart sapması); en az `MIN_BASELINE` maç yoksa z tanımsız. |z| ≥
`NOTABLE_Z` "dikkat çeken" sayılır. Sık görülür: 3 Wyscout liginde takım-maçların %45'inde en
az bir gösterge işaretli (göstergeler ilişkili, dağılımlar kalın kuyruklu) — olağanüstülük
kanıtı değil.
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
    expanded_minutes,
)
from nf_engines.common import data_version_of, engines, team_matches
from nf_graph.builders import PASS_TYPES_PUBLIC, build
from nf_graph.metrics import compute

VERSION = "1.1.0"
NAME = "match_report"
MIN_BASELINE = 5
NOTABLE_Z = 1.5
WINDOW_MINUTES = 15
WINDOW_STARTS = (0, 15, 30, 45, 60, 75, 90)  # son dönem 90+ (uzatmalar)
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


class WindowStat(CanonicalModel):
    """Maç içi akış: genişletilmiş dakika dönemi [start, end); end None = 90+ (uzatmalar).
    Birinci yarı uzatması 45–60 dönemine düşer (dakika `nf_core.expanded_minutes`)."""

    start: int
    end: int | None
    xt: float  # standart xT (yalnız başarılı hareketler)
    passes: int  # başarılı pas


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
    windows: tuple[WindowStat, ...] = ()  # 1.1.0: 15 dakikalık dönemler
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


def _windows(md: MatchData, team: str) -> tuple[WindowStat, ...]:
    minutes = expanded_minutes(md.actions)
    xt = [0.0] * len(WINDOW_STARTS)
    passes = [0] * len(WINDOW_STARTS)
    for a in md.actions:
        if a.team_id != team or a.result is not ActionResult.SUCCESS:
            continue
        i = min(int(minutes[a.action_id] // WINDOW_MINUTES), len(WINDOW_STARTS) - 1)
        if a.xt is not None:
            xt[i] += a.xt
        if a.action_type in PASS_TYPES_PUBLIC:
            passes[i] += 1
    ends: list[int | None] = [*WINDOW_STARTS[1:], None]
    return tuple(
        WindowStat(start=s, end=e, xt=x, passes=p)
        for s, e, x, p in zip(WINDOW_STARTS, ends, xt, passes, strict=True)
    )


_Cache = dict[tuple[str, str], dict[str, float]]


def _values(md: MatchData, team: str, cache: _Cache) -> dict[str, float]:
    key = (md.match.match_id, team)
    if key not in cache:
        cache[key] = {k: fn(md, team) for k, fn in INDICATORS.items()}
    return cache[key]


def _report(
    target: MatchData, team: str, matches: Sequence[MatchData], cache: _Cache, top_n: int
) -> MatchReport:
    m = target.match
    home = team == m.home_team_id
    others = [md for md in team_matches(matches, team) if md.match.match_id != m.match_id]
    current = _values(target, team, cache)
    baseline = [_values(md, team, cache) for md in others]
    indicators = tuple(
        _indicator(key, current[key], [b[key] for b in baseline]) for key in INDICATORS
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
    ranked = sorted(xt, key=lambda p: (-xt[p], p))[:top_n]
    windows = _windows(target, team)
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
        windows=windows,
        provenance=Provenance(
            data_version=data_version_of([target, *others]),
            algorithm=NAME,
            algorithm_version=VERSION,
            params={"match_id": m.match_id, "team_id": team, "top_n": top_n},
        ),
    )


@engines.register(NAME, requires={Capability.EVENTS}, version=VERSION)
def match_report(matches: Sequence[MatchData], request: MatchReportRequest) -> MatchReport:
    target = next((md for md in matches if md.match.match_id == request.match_id), None)
    if target is None:
        raise ValueError(f"maç bulunamadı: {request.match_id}")
    if request.team_id not in (target.match.home_team_id, target.match.away_team_id):
        raise ValueError(f"takım bu maçta oynamıyor: {request.team_id}")
    return _report(target, request.team_id, matches, {}, request.top_n)


def match_reports(matches: Sequence[MatchData], *, top_n: int = 3) -> list[MatchReport]:
    """Kümedeki her maç × iki takım; göstergeler (maç, takım) başına bir kez hesaplanır."""
    cache: _Cache = {}
    return [
        _report(md, team, matches, cache, top_n)
        for md in matches
        for team in (md.match.home_team_id, md.match.away_team_id)
    ]
