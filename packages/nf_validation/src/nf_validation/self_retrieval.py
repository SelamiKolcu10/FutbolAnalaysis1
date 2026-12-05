"""Kendi kendini bulma testi: sezonun ilk yarısındaki oyuncu, ikinci yarıdaki kendisini
ilk k aday içinde buluyor mu?

- Sezon başlama saatine göre maç sayısıyla ikiye bölünür (ilk yarı / ikinci yarı).
- Sorgular: iki yarıda da ≥ `min_minutes` oynayan, kaleci olmayan oyuncuların ilk yarı örneklemi.
- Adaylar: ikinci yarıda ≥ `min_minutes` oynayan tüm oyuncular (sorgu oyuncusu dahil).
- Sıra kötümser: doğru adayla eşit skorlu adaylar önde sayılır.
"""

from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

import numpy as np
from pydantic import Field

from nf_core import CanonicalModel, MatchData
from nf_engines import PhaseGroup
from nf_engines.similarity import SampleSpace, sample_key, similarity_matrix

FIRST, SECOND = "h1", "h2"
_EPOCH = datetime.min.replace(tzinfo=UTC)


class RetrievalScore(CanonicalModel):
    method: str
    phase_group: PhaseGroup
    queries: int
    candidates: int
    hit_at: dict[int, float]
    mrr: float
    ranks: dict[str, int] = Field(default_factory=dict)  # oyuncu → kendini bulduğu sıra
    # Çok ligli havuz teşhisi (`league_of_team` verilince): kendi ligine daraltılmış Hit@k ve
    # ilk 10'daki kendi lig payı fazlası (`league_breakdown`).
    hit_at_within_league: dict[int, float] | None = None
    same_league_excess: float | None = None


def split_season(matches: Sequence[MatchData]) -> tuple[list[MatchData], list[MatchData]]:
    """Başlama saatine (yoksa maç kimliğine) göre sıralayıp maç sayısıyla ikiye böler."""
    ordered = sorted(matches, key=lambda md: (md.match.kickoff or _EPOCH, md.match.match_id))
    half = len(ordered) // 2
    return ordered[:half], ordered[half:]


def ranks_of_self(space: SampleSpace, sim: np.ndarray[Any, np.dtype[np.float64]]) -> dict[str, int]:
    first = {space.player_of[k]: k for k in space.keys_in(FIRST)}
    second_keys = space.keys_in(SECOND)
    cols = np.array([space.index[k] for k in second_keys])
    result: dict[str, int] = {}
    for pid, key in sorted(first.items()):
        target = sample_key(pid, SECOND)
        if target not in space.index:
            continue
        row = sim[space.index[key], cols]
        true = sim[space.index[key], space.index[target]]
        result[pid] = int(np.sum(row >= true))  # kendisi dahil, eşitler önde
    return result


def league_breakdown(
    space: SampleSpace,
    sim: np.ndarray[Any, np.dtype[np.float64]],
    label_of: Mapping[str, str],
    k: int = 10,
) -> tuple[dict[str, int], float]:
    """Birleşik (çok ligli) havuz teşhisi. (1) Aday havuzu sorgunun kendi ligine daraltılmış
    kendi kendini bulma sırası; (2) ilk `k` benzerdeki kendi lig payının, ikinci yarı havuzundaki
    payına göre ortalama fazlası (0 ≈ ligler orantılı karışıyor, yanlılık yok). Düşüş havuz
    büyüklüğünden mi lig farkından mı, ayırmak için (Faz 5h ek teşhis)."""
    second_keys = space.keys_in(SECOND)
    labels = sorted({label_of[c] for c in second_keys})
    share = {lab: float(np.mean([label_of[c] == lab for c in second_keys])) for lab in labels}
    within: dict[str, int] = {}
    excess: list[float] = []
    for pid, key in sorted({space.player_of[q]: q for q in space.keys_in(FIRST)}.items()):
        target = sample_key(pid, SECOND)
        if target not in space.index:
            continue
        row = sim[space.index[key]]
        same = np.array([space.index[c] for c in second_keys if label_of[c] == label_of[key]])
        within[pid] = int(np.sum(row[same] >= row[space.index[target]]))
        top = sorted(second_keys, key=lambda c: (-row[space.index[c]], c))[:k]
        own = float(np.mean([label_of[c] == label_of[key] for c in top]))
        excess.append(own - share[label_of[key]])
    return within, float(np.mean(excess)) if excess else 0.0


def score(ranks: Mapping[str, int], ks: Iterable[int]) -> tuple[dict[int, float], float]:
    values = np.array(list(ranks.values()), dtype=float)
    if values.size == 0:
        return {k: 0.0 for k in ks}, 0.0
    hits = {k: float(np.mean(values <= k)) for k in ks}
    return hits, float(np.mean(1.0 / values))


def self_retrieval(
    matches: Sequence[MatchData],
    methods: Sequence[str],
    phase_groups: Sequence[PhaseGroup],
    *,
    min_minutes: float = 900.0,
    ks: Sequence[int] = (1, 5, 10),
    method_params: Mapping[str, Mapping[str, Any]] | None = None,
    league_of_team: Mapping[str, str] | None = None,
) -> list[RetrievalScore]:
    first, second = split_season(matches)
    results = []
    for group in phase_groups:
        space = SampleSpace({FIRST: first, SECOND: second}, group, min_minutes=min_minutes)
        for method in methods:
            params = dict((method_params or {}).get(method, {}))
            sim = similarity_matrix(space, method, **params)
            ranks = ranks_of_self(space, sim)
            hits, mrr = score(ranks, ks)
            within_hits: dict[int, float] | None = None
            excess: float | None = None
            if league_of_team is not None:
                label_of = {k: league_of_team[space.team_of[k]] for k in space.keys}
                within, excess = league_breakdown(space, sim, label_of)
                within_hits, _ = score(within, ks)
            results.append(
                RetrievalScore(
                    method=method,
                    phase_group=group,
                    queries=len(ranks),
                    candidates=len(space.keys_in(SECOND)),
                    hit_at=hits,
                    mrr=mrr,
                    ranks=ranks,
                    hit_at_within_league=within_hits,
                    same_league_excess=excess,
                )
            )
    return results


def markdown_table(scores: Sequence[RetrievalScore]) -> str:
    ks = sorted({k for s in scores for k in s.hit_at})
    head = (
        "| Faz grubu | Yöntem | Sorgu | Aday | " + " | ".join(f"Hit@{k}" for k in ks) + " | MRR |"
    )
    sep = "| --- | --- | ---: | ---: | " + " | ".join("---:" for _ in ks) + " | ---: |"
    rows = [
        f"| {s.phase_group.value} | {s.method} | {s.queries} | {s.candidates} | "
        + " | ".join(f"{s.hit_at[k]:.3f}" for k in ks)
        + f" | {s.mrr:.3f} |"
        for s in scores
    ]
    return "\n".join([head, sep, *rows])


def league_diagnostic_table(scores: Sequence[RetrievalScore]) -> str:
    """Çok ligli havuz teşhisi tablosu; teşhis yoksa boş metin."""
    rows = [
        f"| {s.phase_group.value} | {s.method} | {s.hit_at_within_league.get(10, 0.0):.3f} "
        f"| {s.same_league_excess:+.3f} |"
        for s in scores
        if s.hit_at_within_league is not None and s.same_league_excess is not None
    ]
    if not rows:
        return ""
    head = (
        "| Faz grubu | Yöntem | Kendi ligine daraltılmış Hit@10 "
        "| İlk 10'da kendi lig payı − beklenen |"
    )
    return "\n".join([head, "| --- | --- | ---: | ---: |", *rows])


class Comparison(CanonicalModel):
    """Yöntem − taban MRR farkı, sorgular üzerinde eşleştirilmiş bootstrap ile %95 aralık."""

    phase_group: PhaseGroup
    method: str
    baseline: str
    mrr_diff: float
    ci_low: float
    ci_high: float
    verdict: str  # better | equal | worse


def compare(
    scores: Sequence[RetrievalScore],
    method: str,
    baselines: Sequence[str],
    *,
    n_boot: int = 2000,
    seed: int = 0,
) -> list[Comparison]:
    """`equal`: aralık 0'ı içeriyor (fark anlamlı değil); `better`/`worse`: aralık 0'ın
    üstünde/altında."""
    by_key = {(s.phase_group, s.method): s for s in scores}
    rng = np.random.default_rng(seed)
    result = []
    for group in sorted({s.phase_group for s in scores}):
        ours = by_key.get((group, method))
        if ours is None:
            continue
        for base in baselines:
            theirs = by_key.get((group, base))
            if theirs is None:
                continue
            players = sorted(set(ours.ranks) & set(theirs.ranks))
            if not players:
                continue
            diff = np.array([1 / ours.ranks[p] - 1 / theirs.ranks[p] for p in players])
            idx = rng.integers(0, len(diff), size=(n_boot, len(diff)))
            boots = diff[idx].mean(axis=1)
            low, high = (float(x) for x in np.quantile(boots, [0.025, 0.975]))
            verdict = "better" if low > 0 else "worse" if high < 0 else "equal"
            result.append(
                Comparison(
                    phase_group=group,
                    method=method,
                    baseline=base,
                    mrr_diff=float(diff.mean()),
                    ci_low=low,
                    ci_high=high,
                    verdict=verdict,
                )
            )
    return result


def comparison_table(comparisons: Sequence[Comparison]) -> str:
    head = "| Faz grubu | Yöntem − taban | MRR farkı | %95 aralık | Sonuç |"
    sep = "| --- | --- | ---: | --- | --- |"
    rows = [
        f"| {c.phase_group.value} | {c.method} − {c.baseline} | {c.mrr_diff:+.3f} | "
        f"[{c.ci_low:+.3f}, {c.ci_high:+.3f}] | {c.verdict} |"
        for c in comparisons
    ]
    return "\n".join([head, sep, *rows])
