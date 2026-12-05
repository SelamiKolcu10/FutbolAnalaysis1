"""Transfer geriye dönük testi (Faz 4 çıkış koşulu).

Kesme (`as_of`, ör. devre arası transfer döneminin başı) "bugün" sayılır; sistem yalnızca
kesmeden önceki maçları görür.
- Gelen oyuncu: takımındaki tüm maçları kesmeden sonra ve kesmeden önce başka takımda
  ≥ `min_minutes_before` dk oynamış.
- Ayrılan oyuncu: kesmeden önce takımda ≥ `min_minutes_before` dk oynamış, sonra hiç oynamamış
  (uzun süreli sakatlık da buraya düşer; gürültü olarak not edilir).

Ölçümler:
1. Sıra: gelen oyuncusu olan her (takım, ayrılan) sorgusu için öneri listesi kurulur; gelenlerin
   en iyi sırası alınır. Benzerlik sırası tüm aday havuzunda (aynı mevki, hedef takım dışı),
   öneri sırası kısa listede (yoksa ıska).
2. Uyum ↔ sonraki performans: her gelen için boşluk = en benzer ayrılan (yoksa kesme öncesi en
   benzer düzenli oyuncu). Uyum skoru kesmede hesaplanır; performans = sonraki dakika payı ve yeni
   takımın pas ağındaki göreli PageRank'i. Spearman korelasyonu.
"""

from collections.abc import Sequence
from datetime import datetime

import numpy as np
from scipy.stats import spearmanr

from nf_core import CanonicalModel, MatchData
from nf_engines import PhaseGroup
from nf_engines.common import PlayerSummary, phases_of, team_matches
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


def slot_for(
    arrival: Arrival,
    similarity: SimilarityResult,
    departures: Sequence[Departure],
    past: Sequence[MatchData],
    min_minutes: float,
) -> tuple[str, float] | None:
    """Gelen oyuncunun dolduracağı boşluk: aynı mevkideki ayrılanlardan rolüne en benzeri; yoksa
    aynı mevkideki en benzer düzenli oyuncu (≥ `min_minutes`, kaleci hariç); o da yoksa mevkiden
    bağımsız aynı sıra. Mevki önce gelir (Faz 3 bulgusu). (oyuncu, benzerlik) döner."""
    team = arrival.to_team_id
    regular = set(
        PlayerSummary(team_matches(past, team), team_id=team).eligible(
            min_minutes, exclude_goalkeepers=True
        )
    )
    gone = {d.player_id for d in departures if d.team_id == team}
    position = PlayerSummary(past).position
    own = position.get(arrival.player_id)
    ranking = similarity.ranking  # benzerliğe göre azalan
    same = [s for s in ranking if position.get(s.player_id) == own]
    slots = (
        [s for s in same if s.player_id in gone]
        or [s for s in same if s.player_id in regular]
        or [s for s in ranking if s.player_id in gone]
        or [s for s in ranking if s.player_id in regular]
    )
    return (slots[0].player_id, slots[0].score) if slots else None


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


def transfer_backtest(
    matches: Sequence[MatchData],
    *,
    as_of: datetime,
    min_minutes_before: float = 450.0,
    shortlist: int = 40,
    mapping_min_minutes: float = 270.0,
    ks: Sequence[int] = (5, 10, 40),
) -> TransferBacktest:
    past = history(matches, as_of)
    arrivals, departures = window_moves(matches, as_of=as_of, min_minutes_before=min_minutes_before)
    arriving_teams = {a.to_team_id for a in arrivals}
    queries_d = [d for d in departures if d.team_id in arriving_teams]

    template = SimilarityRequest(query_player_id="", min_minutes=min_minutes_before, top_n=100_000)
    sims: dict[str, SimilarityResult] = similar_players_many(
        past,
        [
            template.model_copy(update={"query_player_id": p})
            for p in sorted({d.player_id for d in queries_d} | {a.player_id for a in arrivals})
        ],
    )
    position = PlayerSummary(past).position

    outcomes = []
    for dep in queries_d:
        if dep.player_id not in sims:
            continue
        team = dep.team_id
        truth = tuple(a.player_id for a in arrivals if a.to_team_id == team)
        pool = [
            s.player_id
            for s in sims[dep.player_id].ranking
            if s.team_id != team and position.get(s.player_id) == position.get(dep.player_id)
        ]
        sim_ranks = {p: i + 1 for i, p in enumerate(pool)}
        rec = recommend(
            past,
            RecommendationRequest(
                target_team_id=team,
                departing_player_id=dep.player_id,
                min_minutes=min_minutes_before,
                shortlist=shortlist,
                top_n=shortlist,
                as_of=as_of.date(),
                mapping_min_minutes=mapping_min_minutes,
            ),
            similarity=sims[dep.player_id],
        )
        rec_ranks = {c.player_id: c.rank for c in rec.candidates}
        ranked = sorted(truth, key=lambda p: (rec_ranks.get(p, 10**9), sim_ranks.get(p, 10**9), p))
        best = ranked[0] if ranked else None
        outcomes.append(
            QueryOutcome(
                team_id=team,
                departing_player_id=dep.player_id,
                arrivals=truth,
                best_arrival=best,
                similarity_rank=sim_ranks.get(best) if best else None,
                pool_size=len(pool),
                recommendation_rank=rec_ranks.get(best) if best else None,
            )
        )

    arrival_outcomes = []
    for arr in arrivals:
        if arr.player_id not in sims:
            continue
        team = arr.to_team_id
        found = slot_for(arr, sims[arr.player_id], departures, past, min_minutes_before)
        if found is None:
            continue
        slot, slot_score = found
        f = fit(
            past,
            FitRequest(
                target_team_id=team,
                departing_player_id=slot,
                candidate_player_id=arr.player_id,
                mapping_min_minutes=mapping_min_minutes,
            ),
        )
        share, pr = performance_after(matches, arr)
        arrival_outcomes.append(
            ArrivalOutcome(
                player_id=arr.player_id,
                to_team_id=team,
                slot_player_id=slot,
                fit_score=f.score,
                similarity_to_slot=slot_score,
                minutes_share_after=share,
                pagerank_rel_after=pr,
            )
        )

    summary: dict[str, float] = {
        "queries": float(len(outcomes)),
        "arrivals": float(len(arrival_outcomes)),
    }
    rec_r = [q.recommendation_rank for q in outcomes]
    sim_r = [q.similarity_rank for q in outcomes]
    for k in ks:
        if outcomes:
            summary[f"recommendation_hit@{k}"] = float(
                np.mean([r is not None and r <= k for r in rec_r])
            )
            summary[f"similarity_hit@{k}"] = float(
                np.mean([r is not None and r <= k for r in sim_r])
            )
            summary[f"random_hit@{k}"] = float(
                np.mean([min(k, q.pool_size) / q.pool_size for q in outcomes if q.pool_size])
            )
    if outcomes:
        summary["recommendation_mrr"] = float(np.mean([1 / r if r else 0.0 for r in rec_r]))
        summary["similarity_mrr"] = float(np.mean([1 / r if r else 0.0 for r in sim_r]))
        pct = [r / q.pool_size for r, q in zip(sim_r, outcomes, strict=True) if r and q.pool_size]
        summary["similarity_median_percentile"] = float(np.median(pct)) if pct else 1.0
    fits = [a.fit_score for a in arrival_outcomes]
    sims_slot = [a.similarity_to_slot for a in arrival_outcomes]
    for name, perf in (
        ("minutes_share", [a.minutes_share_after for a in arrival_outcomes]),
        ("pagerank_rel", [a.pagerank_rel_after for a in arrival_outcomes]),
    ):
        summary[f"spearman_fit_{name}"] = _spearman(fits, perf)
        summary[f"spearman_similarity_{name}"] = _spearman(sims_slot, perf)
    return TransferBacktest(
        as_of=as_of, queries=tuple(outcomes), arrivals=tuple(arrival_outcomes), summary=summary
    )
