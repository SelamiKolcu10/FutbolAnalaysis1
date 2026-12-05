"""Teknik direktör yedeği testi: düzenli oyuncu yokken hocanın ilk 11'e koyduğu isim, bizim
kadro içi sıralamamızda kaçıncı? Sıralama yalnızca o maçtan önceki veriyle yapılır (backtest).

Aday havuzu: maçtan önce takımda en az bir dakika oynamış, kaleci olmayan ve oyuncunun son
ilk 11'inde yer almayan oyuncular (o 11 zaten sahada; gerçek yedek tanım gereği onlardan biri
olamaz ve bu bilgi maçtan önce bellidir). Kaleci yoklukları atlanır (yedek kaleci seçimi bilgi
taşımaz). Havuzda olmayan gerçek yedek (ilk kez oynayan) ıska sayılır: sıra = havuz + 1.
Sıralar kötümserdir (eşitler önde).

Yöntemler: benzerlik motorunun yöntemleri (`simrank`, `stats_vector`, …), bunların mevki öncelikli
hâli (`position_simrank`: önce aynı mevki, mevki içinde benzerlik) ve iki taban: `minutes` (en çok
dakika) ve `position_minutes` (önce aynı mevki, sonra dakika; ürünün kuralı
`nf_engines.replacement.rule_scores`). `recent<N>_position_minutes`: aynı kural, ama takımın
son N maçında oynamamış aday havuz dışı (ayrılan / uzun sakat; ürün varsayılanı N = 10).
"""

from collections.abc import Callable, Iterable, Mapping, Sequence

import numpy as np
from pydantic import Field

from nf_core import CanonicalModel, MatchData
from nf_engines import PhaseGroup
from nf_engines.common import PlayerSummary, team_matches
from nf_engines.irreplaceability import regulars
from nf_engines.replacement import recent_players, rule_scores
from nf_engines.similarity import SampleSpace, similarity_matrix
from nf_validation.backtest import ReplacementEvent, history, replacement_events

RECENT = {"recent5_position_minutes": 5, "recent10_position_minutes": 10}
BASELINES = ("minutes", "position_minutes", *RECENT)


class ReplacementScore(CanonicalModel):
    method: str
    phase_group: PhaseGroup
    events: int
    ambiguous: int
    mean_pool: float
    hit_at: dict[int, float]
    random_hit_at: dict[int, float]  # rastgele sıralamanın beklenen Hit@k'sı
    mrr: float
    ranks: dict[str, int] = Field(default_factory=dict)  # "oyuncu@maç" → gerçek yedeğin sırası


Scorer = Callable[[str, list[str]], dict[str, float]]


def _scorers(
    past: Sequence[MatchData], team_id: str, methods: Sequence[str], phase_group: PhaseGroup
) -> dict[str, Scorer]:
    summary = PlayerSummary(past, team_id=team_id)

    def minutes(player: str, pool: list[str]) -> dict[str, float]:
        return {c: summary.minutes.get(c, 0.0) for c in pool}

    def position_minutes(player: str, pool: list[str]) -> dict[str, float]:
        return rule_scores(summary, player, pool)

    result: dict[str, Scorer] = {"minutes": minutes, "position_minutes": position_minutes}
    for name, last in RECENT.items():
        recent = recent_players(past, team_id, last=last)

        def recent_position_minutes(
            player: str, pool: list[str], recent: set[str] = recent
        ) -> dict[str, float]:
            return rule_scores(summary, player, pool, recent=recent)

        result[name] = recent_position_minutes
    graph_methods = sorted({m.removeprefix("position_") for m in methods if m not in BASELINES})
    if graph_methods:
        space = SampleSpace({"": past}, phase_group, min_minutes=1.0, exclude_goalkeepers=True)
        for method in graph_methods:
            sim = similarity_matrix(space, method)

            def by_similarity(
                player: str,
                pool: list[str],
                sim: np.ndarray = sim,  # type: ignore[type-arg]
            ) -> dict[str, float]:
                if player not in space.index:
                    return dict.fromkeys(pool, 0.0)
                row = sim[space.index[player]]
                return {
                    c: float(row[space.index[c]]) if c in space.index else -np.inf for c in pool
                }

            result[method] = by_similarity

            def position_first(
                player: str, pool: list[str], base: Scorer = by_similarity
            ) -> dict[str, float]:
                # önce aynı mevki, mevki içinde benzerlik (skorlar ≤ 1, bonus 10)
                pos = summary.position.get(player)
                scores = base(player, pool)
                return {
                    c: (10.0 if summary.position.get(c) == pos else 0.0) + scores[c] for c in pool
                }

            result[f"position_{method}"] = position_first
    return {m: result[m] for m in methods}


def _pool(past: Sequence[MatchData], team_id: str, event: ReplacementEvent) -> list[str]:
    summary = PlayerSummary(past, team_id=team_id)
    taken = {event.player_id, *event.previous_starters}
    return [p for p in summary.eligible(1.0, exclude_goalkeepers=True) if p not in taken]


def _rank(scores: Mapping[str, float], truth: str, pool_size: int) -> int:
    if truth not in scores or scores[truth] == float("-inf"):  # havuz dışı = ıska
        return pool_size + 1
    true = scores[truth]
    return int(sum(1 for v in scores.values() if v >= true))


def manager_replacement(
    matches: Sequence[MatchData],
    *,
    team_ids: Iterable[str] | None = None,
    methods: Sequence[str] = ("simrank", "stats_vector", "position_simrank", *BASELINES),
    phase_group: PhaseGroup = PhaseGroup.IN_POSSESSION,
    min_share: float = 0.5,
    min_minutes: float = 900.0,
    present_min_minutes: int = 60,
    ks: Sequence[int] = (1, 3, 5),
) -> list[ReplacementScore]:
    teams = sorted(
        set(team_ids)
        if team_ids is not None
        else {t for md in matches for t in (md.match.home_team_id, md.match.away_team_id)}
    )
    ranks: dict[str, dict[str, int]] = {m: {} for m in methods}
    pools: list[int] = []
    ambiguous = 0
    for team in teams:
        own = team_matches(matches, team)
        position = PlayerSummary(own, team_id=team).position
        events: list[ReplacementEvent] = []
        for pid in regulars(own, team, min_share=min_share, min_minutes=min_minutes):
            if position.get(pid) == "GK":
                continue
            found, unclear = replacement_events(
                own, team, pid, present_min_minutes=present_min_minutes
            )
            events += found
            ambiguous += unclear
        scorers_by_match: dict[str, dict[str, Scorer]] = {}
        for ev in events:
            if ev.kickoff is None:
                continue
            past = history(own, ev.kickoff)
            pool = _pool(past, team, ev)
            if not pool:
                continue
            if ev.match_id not in scorers_by_match:
                scorers_by_match[ev.match_id] = _scorers(past, team, methods, phase_group)
            pools.append(len(pool))
            for method, scorer in scorers_by_match[ev.match_id].items():
                scores = scorer(ev.player_id, pool)
                ranks[method][f"{ev.player_id}@{ev.match_id}"] = _rank(
                    scores, ev.replacement_id, len(pool)
                )

    random_hits = {k: float(np.mean([min(k, n) / n for n in pools])) if pools else 0.0 for k in ks}
    results = []
    for method in methods:
        values = np.array(list(ranks[method].values()), dtype=float)
        hits = {k: float(np.mean(values <= k)) if values.size else 0.0 for k in ks}
        results.append(
            ReplacementScore(
                method=method,
                phase_group=phase_group,
                events=int(values.size),
                ambiguous=ambiguous,
                mean_pool=float(np.mean(pools)) if pools else 0.0,
                hit_at=hits,
                random_hit_at=random_hits,
                mrr=float(np.mean(1.0 / values)) if values.size else 0.0,
                ranks=ranks[method],
            )
        )
    return results


def replacement_table(scores: Sequence[ReplacementScore]) -> str:
    ks = sorted({k for s in scores for k in s.hit_at})
    head = "| Yöntem | Olay | Ort. havuz | " + " | ".join(f"Hit@{k}" for k in ks) + " | MRR |"
    sep = "| --- | ---: | ---: | " + " | ".join("---:" for _ in ks) + " | ---: |"
    rows = [
        f"| {s.method} | {s.events} | {s.mean_pool:.1f} | "
        + " | ".join(f"{s.hit_at[k]:.3f}" for k in ks)
        + f" | {s.mrr:.3f} |"
        for s in scores
    ]
    if scores:
        r = scores[0]
        rows.append(
            f"| (rastgele) | {r.events} | {r.mean_pool:.1f} | "
            + " | ".join(f"{r.random_hit_at[k]:.3f}" for k in ks)
            + " | — |"
        )
    return "\n".join([head, sep, *rows])
