"""Transfer geriye dönük testi (Faz 4 çıkış koşulu).

Kesme (`as_of`, ör. devre arası transfer döneminin başı) "bugün" sayılır; sistem yalnızca
kesmeden önceki maçları görür.
- Gelen oyuncu: takımındaki tüm maçları kesmeden sonra ve kesmeden önce başka takımda
  ≥ `min_minutes_before` dk oynamış.
- Ayrılan oyuncu: kesmeden önce takımda ≥ `min_minutes_before` dk oynamış, sonra hiç oynamamış
  (uzun süreli sakatlık da buraya düşer; gürültü olarak not edilir).

Ölçümler:
1. Sıra, iki çerçeve. Her sorgu için öneri listesi kurulur. Benzerlik sırası tüm aday havuzunda
   (aynı mevki, hedef takım dışı), öneri sırası kısa listede (yoksa ıska) ölçülür.
   - `departure`: gelen oyuncusu olan takımın her ayrılanı bir sorgudur; gelenlerin en iyi sırası.
   - `need`: her gelen için kulübün aradığı mevki bilinir; boşluk `need_slot` (gelenin kimliğini
     kullanmaz). Mimari "ayrılanın yerine gelen" sorusu `departure`, "o mevki için sistem kimi
     önerirdi" sorusu `need` çerçevesidir.
2. Uyum ↔ sonraki performans: her gelen için uyum skoru `need_slot` boşluğuyla kesmede hesaplanır;
   performans = sonraki dakika payı ve yeni takımın pas ağındaki göreli PageRank'i. Spearman.
"""

from collections.abc import Sequence
from datetime import datetime

import numpy as np
from scipy.stats import spearmanr

from nf_core import CanonicalModel, MatchData
from nf_engines import PhaseGroup
from nf_engines.common import PlayerSummary, PositionLevel, phases_of, team_matches
from nf_engines.fit import FitRequest, fit
from nf_engines.irreplaceability import chronological
from nf_engines.recommendation import RecommendationRequest, recommend
from nf_engines.similarity import SimilarityRequest, SimilarityResult, similar_players_many
from nf_graph.builders import build
from nf_graph.metrics import compute
from nf_validation.backtest import future, history


class Arrival(CanonicalModel):
    player_id: str
    from_team_id: str
    to_team_id: str
    first_kickoff: datetime
    minutes_before: float


class Departure(CanonicalModel):
    team_id: str
    player_id: str
    minutes_before: float


class QueryOutcome(CanonicalModel):
    framing: str  # departure: (takım, ayrılan) sorgusu · need: gelen oyuncunun mevkisi biliniyor
    team_id: str
    departing_player_id: str
    arrivals: tuple[str, ...]
    best_arrival: str | None
    similarity_rank: int | None  # aday havuzunda (None = havuzda değil: mevki farkı vb.)
    pool_size: int
    recommendation_rank: int | None  # kısa listede (None = ıska)


class ArrivalOutcome(CanonicalModel):
    player_id: str
    to_team_id: str
    slot_player_id: str
    fit_score: float
    similarity_to_slot: float
    minutes_share_after: float
    pagerank_rel_after: float


class TransferBacktest(CanonicalModel):
    as_of: datetime
    position_level: PositionLevel = PositionLevel.COARSE
    queries: tuple[QueryOutcome, ...]
    arrivals: tuple[ArrivalOutcome, ...]
    summary: dict[str, float]


def window_moves(
    matches: Sequence[MatchData], *, as_of: datetime, min_minutes_before: float
) -> tuple[list[Arrival], list[Departure]]:
    past, later = history(matches, as_of), future(matches, as_of)
    before: dict[tuple[str, str], float] = {}
    for md in past:
        for a in md.appearances:
            key = (a.player_id, a.team_id)
            before[key] = before.get(key, 0.0) + a.minutes_played
    first_after: dict[tuple[str, str], datetime] = {}
    for md in chronological(later):
        for a in md.appearances:
            if a.minutes_played > 0 and md.match.kickoff is not None:
                first_after.setdefault((a.player_id, a.team_id), md.match.kickoff)

    arrivals = []
    for (pid, team), kickoff in sorted(first_after.items()):
        if before.get((pid, team), 0.0) > 0:
            continue
        origins = [(m, t) for (p, t), m in before.items() if p == pid and t != team]
        if not origins:
            continue
        minutes, origin = max(origins)
        if minutes >= min_minutes_before:
            arrivals.append(
                Arrival(
                    player_id=pid,
                    from_team_id=origin,
                    to_team_id=team,
                    first_kickoff=kickoff,
                    minutes_before=minutes,
                )
            )
    departures = sorted(
        (
            Departure(team_id=team, player_id=pid, minutes_before=m)
            for (pid, team), m in before.items()
            if m >= min_minutes_before and (pid, team) not in first_after
        ),
        key=lambda d: (d.team_id, d.player_id),
    )
    return arrivals, departures


def need_slot(
    arrival: Arrival,
    departures: Sequence[Departure],
    past: Sequence[MatchData],
    min_minutes: float,
    position_level: PositionLevel | str = PositionLevel.COARSE,
) -> str | None:
    """Kulübün doldurmak istediği boşluk, yalnızca gelen oyuncunun mevkisi bilinerek: o mevkiden
    ayrılan (birden çoksa en çok dakikalı); yoksa o mevkide en çok dakika almış düzenli oyuncu."""
    team = arrival.to_team_id
    position = PlayerSummary(past).positions(position_level)
    wanted = position.get(arrival.player_id)
    gone = [d for d in departures if d.team_id == team and position.get(d.player_id) == wanted]
    if gone:
        return max(gone, key=lambda d: (d.minutes_before, d.player_id)).player_id
    own = PlayerSummary(team_matches(past, team), team_id=team)
    regulars = [p for p in own.eligible(min_minutes) if position.get(p) == wanted]
    return max(regulars, key=lambda p: (own.minutes[p], p)) if regulars else None


def performance_after(matches: Sequence[MatchData], arrival: Arrival) -> tuple[float, float]:
    own = [
        md
        for md in team_matches(matches, arrival.to_team_id)
        if md.match.kickoff is not None and md.match.kickoff >= arrival.first_kickoff
    ]
    if not own:
        return 0.0, 0.0
    minutes = PlayerSummary(own, team_id=arrival.to_team_id).minutes.get(arrival.player_id, 0.0)
    g = build(
        "pass_network", own, team_id=arrival.to_team_id, phases=phases_of(PhaseGroup.IN_POSSESSION)
    )
    pr = compute("pagerank", g) if g.edges else {}
    return minutes / (90.0 * len(own)), pr.get(arrival.player_id, 0.0) * len(g.nodes)


def _spearman(x: list[float], y: list[float]) -> float:
    if len(x) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return 0.0
    return float(spearmanr(x, y).statistic)


def _hits(outcomes: Sequence[QueryOutcome], prefix: str, ks: Sequence[int]) -> dict[str, float]:
    if not outcomes:
        return {f"{prefix}_queries": 0.0}
    rec_r = [q.recommendation_rank for q in outcomes]
    sim_r = [q.similarity_rank for q in outcomes]
    out = {f"{prefix}_queries": float(len(outcomes))}
    for k in ks:
        out[f"{prefix}_recommendation_hit@{k}"] = float(
            np.mean([bool(r and r <= k) for r in rec_r])
        )
        out[f"{prefix}_similarity_hit@{k}"] = float(np.mean([bool(r and r <= k) for r in sim_r]))
        out[f"{prefix}_random_hit@{k}"] = float(
            np.mean([min(k, q.pool_size) / q.pool_size for q in outcomes if q.pool_size])
        )
    out[f"{prefix}_recommendation_mrr"] = float(np.mean([1 / r if r else 0.0 for r in rec_r]))
    out[f"{prefix}_similarity_mrr"] = float(np.mean([1 / r if r else 0.0 for r in sim_r]))
    pct = [r / q.pool_size for r, q in zip(sim_r, outcomes, strict=True) if r and q.pool_size]
    out[f"{prefix}_similarity_median_percentile"] = float(np.median(pct)) if pct else 1.0
    return out


def transfer_backtest(
    matches: Sequence[MatchData],
    *,
    as_of: datetime,
    min_minutes_before: float = 450.0,
    shortlist: int = 40,
    mapping_min_minutes: float = 270.0,
    ks: Sequence[int] = (5, 10, 40),
    position_level: PositionLevel | str = PositionLevel.COARSE,
) -> TransferBacktest:
    level = PositionLevel(position_level)
    past = history(matches, as_of)
    arrivals, departures = window_moves(matches, as_of=as_of, min_minutes_before=min_minutes_before)
    arriving_teams = {a.to_team_id for a in arrivals}
    departure_queries = [
        (d.team_id, d.player_id, tuple(a.player_id for a in arrivals if a.to_team_id == d.team_id))
        for d in departures
        if d.team_id in arriving_teams
    ]
    slots = {
        a.player_id: need_slot(a, departures, past, min_minutes_before, level) for a in arrivals
    }
    need_queries = [
        (a.to_team_id, slot, (a.player_id,))
        for a in arrivals
        if (slot := slots[a.player_id]) is not None
    ]
    template = SimilarityRequest(query_player_id="", min_minutes=min_minutes_before, top_n=100_000)
    wanted = {q[1] for q in departure_queries + need_queries}
    sims: dict[str, SimilarityResult] = similar_players_many(
        past, [template.model_copy(update={"query_player_id": p}) for p in sorted(wanted)]
    )
    position = PlayerSummary(past).positions(level)

    def evaluate(framing: str, team: str, slot: str, truth: tuple[str, ...]) -> QueryOutcome:
        pool = [
            s.player_id
            for s in sims[slot].ranking
            if s.team_id != team and position.get(s.player_id) == position.get(slot)
        ]
        sim_ranks = {p: i + 1 for i, p in enumerate(pool)}
        rec = recommend(
            past,
            RecommendationRequest(
                target_team_id=team,
                departing_player_id=slot,
                min_minutes=min_minutes_before,
                shortlist=shortlist,
                top_n=shortlist,
                as_of=as_of.date(),
                mapping_min_minutes=mapping_min_minutes,
                position_level=level,
            ),
            similarity=sims[slot],
        )
        rec_ranks = {c.player_id: c.rank for c in rec.candidates}
        ranked = sorted(truth, key=lambda p: (rec_ranks.get(p, 10**9), sim_ranks.get(p, 10**9), p))
        best = ranked[0] if ranked else None
        return QueryOutcome(
            framing=framing,
            team_id=team,
            departing_player_id=slot,
            arrivals=truth,
            best_arrival=best,
            similarity_rank=sim_ranks.get(best) if best else None,
            pool_size=len(pool),
            recommendation_rank=rec_ranks.get(best) if best else None,
        )

    outcomes = [
        evaluate(framing, team, slot, truth)
        for framing, queries in (("departure", departure_queries), ("need", need_queries))
        for team, slot, truth in queries
        if slot in sims
    ]

    arrival_outcomes = []
    for arr in arrivals:
        slot = slots[arr.player_id]
        if slot is None or slot not in sims:
            continue
        f = fit(
            past,
            FitRequest(
                target_team_id=arr.to_team_id,
                departing_player_id=slot,
                candidate_player_id=arr.player_id,
                mapping_min_minutes=mapping_min_minutes,
            ),
        )
        share, pr = performance_after(matches, arr)
        score = next((s.score for s in sims[slot].ranking if s.player_id == arr.player_id), 0.0)
        arrival_outcomes.append(
            ArrivalOutcome(
                player_id=arr.player_id,
                to_team_id=arr.to_team_id,
                slot_player_id=slot,
                fit_score=f.score,
                similarity_to_slot=score,
                minutes_share_after=share,
                pagerank_rel_after=pr,
            )
        )

    summary: dict[str, float] = {"arrivals": float(len(arrival_outcomes))}
    for framing in ("departure", "need"):
        summary |= _hits([q for q in outcomes if q.framing == framing], framing, ks)
    fits = [a.fit_score for a in arrival_outcomes]
    sims_slot = [a.similarity_to_slot for a in arrival_outcomes]
    for name, perf in (
        ("minutes_share", [a.minutes_share_after for a in arrival_outcomes]),
        ("pagerank_rel", [a.pagerank_rel_after for a in arrival_outcomes]),
    ):
        summary[f"spearman_fit_{name}"] = _spearman(fits, perf)
        summary[f"spearman_similarity_{name}"] = _spearman(sims_slot, perf)
    return TransferBacktest(
        as_of=as_of,
        position_level=level,
        queries=tuple(outcomes),
        arrivals=tuple(arrival_outcomes),
        summary=summary,
    )
