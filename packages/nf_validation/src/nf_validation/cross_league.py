"""Ligler arası benzerlik doğrulaması (Faz 5i): komşu listelerinin rol tutarlılığı.

Kendi kendini bulma testi "diğer liglerde benzer roller" listesini sınayamaz: oyuncunun sezonun
öbür yarısı hep kendi ligindedir. Önceden konan ölçüt: ilk `top` komşuda sorguyla aynı (ince)
mevkideki oyuncu payı, sorgular üzerinden ortalama. Taban: aynı havuzdan rastgele seçimde
beklenen pay. Kural: diğer ligler listesi lig içi listeden en fazla `tolerance` düşük olabilir.
"""

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import Any, Literal

from nf_core import CanonicalModel
from nf_engines import PhaseGroup

Pool = Literal["league", "other_leagues"]


class PositionAgreement(CanonicalModel):
    pool: Pool
    phase_group: PhaseGroup
    queries: int  # mevkii bilinen ve komşusu olan sorgu satırı
    share: float  # ilk `top` komşuda aynı mevki payı (sorgu ortalaması)
    baseline: float  # aynı havuzdan rastgele seçimde beklenen pay (sorgu ortalaması)


class CrossLeagueVerdict(CanonicalModel):
    phase_group: PhaseGroup
    league: float
    other_leagues: float
    difference: float  # diğer ligler − lig içi
    passed: bool


def position_agreement(
    rows: Iterable[Mapping[str, Any]],
    positions: Mapping[str, str | None],
    league_of_player: Mapping[str, str],
    pool: Pool,
    top: int = 5,
) -> list[PositionAgreement]:
    """`rows`: `similar` (`competition_id` = havuzun ligi) ya da `similar_other_leagues`
    (`competition_id` = dışlanan lig) satırları. `league_of_player`: uygun adaylar → ligi; taban
    havuzu lig içinde o lig, diğer liglerde o lig dışı (sorgu hariç)."""
    by_league: dict[str, Counter[str | None]] = {}
    for player, league in league_of_player.items():
        by_league.setdefault(league, Counter())[positions.get(player)] += 1
    per_phase: dict[PhaseGroup, list[tuple[float, float]]] = {}
    for row in rows:
        query = row["player_id"]
        pos = positions.get(query)
        neighbours = [r["player_id"] for r in row["ranking"][:top]]
        if pos is None or not neighbours:
            continue
        share = sum(positions.get(n) == pos for n in neighbours) / len(neighbours)
        comp = row["competition_id"]
        leagues = [lg for lg in by_league if (lg == comp) == (pool == "league")]
        same = sum(by_league[lg][pos] for lg in leagues)
        total = sum(by_league[lg].total() for lg in leagues)
        if league_of_player.get(query) in leagues:  # sorgu kendi adayı değil
            same, total = same - 1, total - 1
        baseline = same / total if total > 0 else 0.0
        per_phase.setdefault(PhaseGroup(row["phase_group"]), []).append((share, baseline))
    order = list(PhaseGroup)
    return [
        PositionAgreement(
            pool=pool,
            phase_group=phase,
            queries=len(values),
            share=sum(s for s, _ in values) / len(values),
            baseline=sum(b for _, b in values) / len(values),
        )
        for phase, values in sorted(per_phase.items(), key=lambda kv: order.index(kv[0]))
    ]


def cross_league_verdicts(
    agreements: Sequence[PositionAgreement], tolerance: float = 0.05
) -> list[CrossLeagueVerdict]:
    """Faz başına: diğer ligler payı ≥ lig içi payı − `tolerance` ise geçer."""
    league = {a.phase_group: a.share for a in agreements if a.pool == "league"}
    other = {a.phase_group: a.share for a in agreements if a.pool == "other_leagues"}
    return [
        CrossLeagueVerdict(
            phase_group=phase,
            league=league[phase],
            other_leagues=other[phase],
            difference=other[phase] - league[phase],
            passed=other[phase] >= league[phase] - tolerance,
        )
        for phase in PhaseGroup
        if phase in league and phase in other
    ]


def markdown_table(
    agreements: Sequence[PositionAgreement], verdicts: Sequence[CrossLeagueVerdict], top: int
) -> str:
    lines = [
        f"| Faz grubu | Havuz | Sorgu | İlk {top}'te aynı mevki | Rastgele tabanı |",
        "| --- | --- | ---: | ---: | ---: |",
        *(
            f"| {a.phase_group.value} | {a.pool} | {a.queries} | {a.share:.3f} | {a.baseline:.3f} |"
            for a in agreements
        ),
        "",
        "| Faz grubu | Lig içi | Diğer ligler | Fark | Karar |",
        "| --- | ---: | ---: | ---: | --- |",
        *(
            f"| {v.phase_group.value} | {v.league:.3f} | {v.other_leagues:.3f} | "
            f"{v.difference:+.3f} | {'geçti' if v.passed else 'geçmedi'} |"
            for v in verdicts
        ),
    ]
    return "\n".join(lines)
