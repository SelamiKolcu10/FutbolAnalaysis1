"""Transfer önerisi: motor değil, orkestrasyon. Benzerlik → Uyum → Pazar sonuçlarını kulübün
ağırlıklarıyla birleştirir ve her aday için açıklamalı bir sıralama üretir.

1. Giden oyuncuya lig çapı benzerlik (önceden hesaplanmış sonuç verilebilir); hedef takım
   oyuncuları ve (varsayılan) farklı mevkidekiler çıkarılır.
2. Pazar filtreleri kısa listeden önce uygulanır: yaş (`max_age`) ve değer bandı (`value_rule`
   ile kesmedeki kadrodan türetilir, varsayılan `squad_max` = kulübün en değerli düzenli
   oyuncusunun değeri tavan; açık `min_value_eur`/`max_value_eur` o yönü ezer). Değeri ya
   da doğum tarihi bilinmeyen aday geçer. Kalanlardan ilk `shortlist` aday seçilir.
3. Her aday için Fit (toparlanma skoru) ve tüm adaylar için Market (yakınlık, gerekçeler).
4. Üç bileşen aday listesi içinde yüzdelik dilime çevrilir (skorlar kalibre değil) ve ağırlıklı
   ortalaması alınır.
"""

from collections.abc import Mapping, Sequence
from datetime import date

from pydantic import Field, field_validator

from nf_core import CanonicalModel, Capability, MatchData, Provenance
from nf_engines.common import PhaseGroup, PlayerSummary, PositionLevel, data_version_of, engines
from nf_engines.fit import FitRequest, FitResult, fit
from nf_engines.market import (
    MarketCandidate,
    MarketContext,
    MarketRequest,
    ValueBand,
    ValueRule,
    latest_values,
    market,
    squad_values,
    value_band,
)
from nf_engines.similarity import SimilarityRequest, SimilarityResult, similar_players

VERSION = "1.3.0"
NAME = "recommendation"
COMPONENTS = ("similarity", "fit", "market")


class RecommendationRequest(CanonicalModel):
    target_team_id: str
    departing_player_id: str
    phase_group: PhaseGroup = PhaseGroup.IN_POSSESSION
    weights: dict[str, float] = Field(
        default_factory=lambda: {"similarity": 0.4, "fit": 0.4, "market": 0.2}
    )
    similarity_method: str = "simrank"
    min_minutes: float = Field(default=900.0, ge=0)
    mapping_min_minutes: float = Field(default=270.0, ge=0)
    same_position: bool = True
    position_level: PositionLevel = PositionLevel.COARSE  # fine: merkez/kenar ayrımı
    shortlist: int = Field(default=40, ge=1)
    top_n: int = Field(default=10, ge=1)
    as_of: date | None = None
    max_age: float | None = Field(default=None, gt=0)
    max_value_eur: float | None = Field(default=None, gt=0)
    min_value_eur: float | None = Field(default=None, gt=0)
    # Faz 5f: squad_max önceden konan kuralı geçti (bkz. docs/plans/2026-12-06-faz5f-…);
    # bağlamda değer yoksa etkisiz
    value_rule: ValueRule = ValueRule.SQUAD_MAX

    @field_validator("weights")
    @classmethod
    def _known(cls, value: dict[str, float]) -> dict[str, float]:
        unknown = set(value) - set(COMPONENTS)
        if unknown or any(w < 0 for w in value.values()) or not any(value.values()):
            raise ValueError(f"geçersiz ağırlık: {value} (bileşenler {COMPONENTS}, ≥ 0)")
        return value


class Recommendation(CanonicalModel):
    rank: int
    player_id: str
    team_id: str
    score: float  # 0–1, ağırlıklı yüzdelik
    similarity_rank: int  # giden oyuncuya benzerlikte lig sırası (1 = en benzer)
    similarity: float
    fit_score: float
    market_proximity: float
    passes_filters: bool
    fit: FitResult
    market: MarketCandidate
    explanation: str


class RecommendationResult(CanonicalModel):
    target_team_id: str
    departing_player_id: str
    candidates: tuple[Recommendation, ...]
    pool_size: int  # filtrelerden sonra, kısa listeden önceki aday sayısı
    filtered_out: int = 0  # pazar filtreleriyle havuzdan çıkan aday sayısı
    value_band: ValueBand | None = None
    provenance: Provenance


def _percentile(values: Mapping[str, float]) -> dict[str, float]:
    items = list(values.values())
    return {k: sum(w <= v for w in items) / len(items) for k, v in values.items()}


def _name(names: Mapping[str, str], pid: str) -> str:
    return names.get(pid, pid)


def _explain(names: Mapping[str, str], f: FitResult, m: MarketCandidate, sim_rank: int) -> str:
    links = len(f.restored_links) + len(f.broken_links)
    parts = [
        f"{_name(names, f.candidate_player_id)} ({_name(names, f.source_team_id)}): "
        f"{len(f.restored_links)}/{links} kilit bağlantıyı onarıyor "
        f"(pas hacmi toparlanması %{100 * f.recovery.get('pass_volume', 0.0):.0f})",
        f"benzerlikte {sim_rank}. sırada",
    ]
    if f.broken_links:
        parts.append("kopuk kalan: " + ", ".join(_name(names, x.player_id) for x in f.broken_links))
    parts.extend(m.reasons)
    return "; ".join(parts)


@engines.register(NAME, requires={Capability.EVENTS, Capability.LINEUPS}, version=VERSION)
def recommend(
    matches: Sequence[MatchData],
    request: RecommendationRequest,
    *,
    context: MarketContext | None = None,
    similarity: SimilarityResult | None = None,
) -> RecommendationResult:
    target, d = request.target_team_id, request.departing_player_id
    if similarity is None:
        similarity = similar_players(
            matches,
            SimilarityRequest(
                query_player_id=d,
                method=request.similarity_method,
                phase_group=request.phase_group,
                min_minutes=request.min_minutes,
                top_n=100_000,
            ),
        )
    ctx = context or MarketContext()
    positions = PlayerSummary(matches).positions(request.position_level)
    position = positions.get(d)
    candidates_pool = [
        s
        for s in similarity.ranking
        if s.team_id != target
        and (not request.same_position or positions.get(s.player_id) == position)
    ]
    values = latest_values(ctx.values, request.as_of)
    band = value_band(
        request.value_rule,
        squad_values=squad_values(matches, target, values, min_minutes=request.min_minutes),
        slot_value=values.get(d),
    )
    explicit = {"min_eur": request.min_value_eur, "max_eur": request.max_value_eur}
    band = band.model_copy(update={k: v for k, v in explicit.items() if v is not None})
    births = {p.player_id: p.birth_date for p in ctx.players}

    def too_old(pid: str) -> bool:
        birth = births.get(pid)
        if request.max_age is None or request.as_of is None or birth is None:
            return False
        return (request.as_of - birth).days / 365.25 > request.max_age

    pool = [
        s
        for s in candidates_pool
        if band.admits(values.get(s.player_id)) and not too_old(s.player_id)
    ]
    sim_rank = {s.player_id: i + 1 for i, s in enumerate(similarity.ranking)}
    shortlist = pool[: request.shortlist]
    ids = tuple(s.player_id for s in shortlist)
    names = {p.player_id: p.name for p in ctx.players} | {t.team_id: t.name for t in ctx.teams}

    fits = {
        c: fit(
            matches,
            FitRequest(
                target_team_id=target,
                departing_player_id=d,
                candidate_player_id=c,
                phase_group=request.phase_group,
                mapping_min_minutes=request.mapping_min_minutes,
            ),
        )
        for c in ids
    }
    markets = (
        {
            m.player_id: m
            for m in market(
                matches,
                MarketRequest(
                    target_team_id=target,
                    candidate_player_ids=ids,
                    as_of=request.as_of,
                    max_age=request.max_age,
                    max_value_eur=band.max_eur,
                    min_value_eur=band.min_eur,
                ),
                context=ctx,
            ).candidates
        }
        if ids
        else {}
    )
    pct = {
        "similarity": _percentile({s.player_id: s.score for s in shortlist}),
        "fit": _percentile({c: f.score for c, f in fits.items()}),
        "market": _percentile({c: m.proximity for c, m in markets.items()}),
    }
    total = sum(request.weights.values())
    scored = []
    for s in shortlist:
        c = s.player_id
        score = sum(w * pct[k][c] for k, w in request.weights.items()) / total
        scored.append((not markets[c].passes_filters, -score, c, score, s))
    scored.sort(key=lambda x: (x[0], x[1], x[2]))

    candidates = tuple(
        Recommendation(
            rank=i + 1,
            player_id=c,
            team_id=s.team_id,
            score=score,
            similarity_rank=sim_rank[c],
            similarity=s.score,
            fit_score=fits[c].score,
            market_proximity=markets[c].proximity,
            passes_filters=markets[c].passes_filters,
            fit=fits[c],
            market=markets[c],
            explanation=_explain(names, fits[c], markets[c], sim_rank[c]),
        )
        for i, (_, _, c, score, s) in enumerate(scored[: request.top_n])
    )
    return RecommendationResult(
        target_team_id=target,
        departing_player_id=d,
        candidates=candidates,
        pool_size=len(pool),
        filtered_out=len(candidates_pool) - len(pool),
        value_band=band,
        provenance=Provenance(
            data_version=data_version_of(matches),
            algorithm=NAME,
            algorithm_version=VERSION,
            params=request.model_dump(mode="json"),
        ),
    )
