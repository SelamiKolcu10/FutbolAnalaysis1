"""Rakip raporu (Faz 7a): mevcut, doğrulanmış sonuçlardan tek sayfalık takım özeti.

Yeni model yok: rol profilleri (`ProfileService`) ve vazgeçilmezlik (`ImpactService`, olası yedekle)
birleştirilir. Bölümler, en çok `TOP_N` oyuncu (profil bölümlerinde ≥ `MIN_MINUTES` dk, kaleci
hariç). Etiket ve açıklama metinleri istemcidedir (`@nf/domain`).
"""

from collections.abc import Callable, Sequence

from pydantic import BaseModel

from nf_engines import PhaseGroup
from nf_services.impacts import ImpactService, PlayerImpactOut
from nf_services.profiles import ProfileService, RoleProfileOut
from nf_storage.protocols import ResultStore

TOP_N = 3
MIN_MINUTES = 900.0
_GOALKEEPER = "GK"
ATTACK_METRIC = "global_efficiency"  # senaryo ekranının varsayılanı: topun dolaşımı
DEFENCE_METRIC = "pass_volume"  # pres zinciri: Faz 6g'de kuralı geçen tek metrik


class ReportPlayer(BaseModel):
    player_id: str
    player_name: str
    player_short_name: str | None = None
    position: str | None = None
    value: float
    observed: float | None = None  # bağımlılık bölümlerinde gözlenen etki
    observed_absent: int | None = None  # gözlenen etkinin dayandığı yokluk maçı
    replacement_name: str | None = None  # olası ilk yedek (hücum bağımlılığı)


class ReportSection(BaseModel):
    key: str  # build_up | threat | press | dependency_attack | dependency_defence
    metric: str
    players: list[ReportPlayer]


class ReportLink(BaseModel):
    source_id: str
    source_name: str
    target_id: str
    target_name: str
    passes: float  # sezonda iki yöndeki başarılı pas


class TeamReportOut(BaseModel):
    team_id: str
    min_minutes: float
    sections: list[ReportSection]
    key_link: ReportLink | None
    data_version: str


def _label(p: RoleProfileOut | PlayerImpactOut) -> str:
    return p.player_short_name or p.player_name


class ReportService:
    def __init__(self, store: ResultStore) -> None:
        self.profiles = ProfileService(store)
        self.impacts = ImpactService(store)

    def team_report(self, team_id: str) -> TeamReportOut | None:
        all_profiles = self.profiles.team_profiles(team_id)
        if not all_profiles:
            return None
        eligible = [
            p for p in all_profiles if p.minutes >= MIN_MINUTES and p.position != _GOALKEEPER
        ]
        attack = [p for p in eligible if p.phase_group is PhaseGroup.IN_POSSESSION]
        defence = [p for p in eligible if p.phase_group is PhaseGroup.OUT_OF_POSSESSION]
        position = {p.player_id: p.position for p in all_profiles}

        def top(
            profiles: Sequence[RoleProfileOut], key: str, value: Callable[[RoleProfileOut], float]
        ) -> ReportSection:
            ranked = sorted(profiles, key=lambda p: (-value(p), p.player_id))[:TOP_N]
            return ReportSection(
                key=key,
                metric=key,
                players=[
                    ReportPlayer(
                        player_id=p.player_id,
                        player_name=p.player_name,
                        player_short_name=p.player_short_name,
                        position=p.position,
                        value=value(p),
                    )
                    for p in ranked
                ],
            )

        sections = [
            top(attack, "build_up", lambda p: p.pagerank),
            top(attack, "threat", lambda p: p.xt_per90),
            top(defence, "press", lambda p: p.press_out_per90),
        ]
        for key, group, metric in (
            ("dependency_attack", PhaseGroup.IN_POSSESSION, ATTACK_METRIC),
            ("dependency_defence", PhaseGroup.OUT_OF_POSSESSION, DEFENCE_METRIC),
        ):
            impact = self.impacts.team_impact(team_id, group)
            players = [] if impact is None else impact.players
            ranked = sorted(players, key=lambda p: (-p.simulated.get(metric, 0.0), p.player_id))
            sections.append(
                ReportSection(
                    key=key,
                    metric=metric,
                    players=[
                        ReportPlayer(
                            player_id=p.player_id,
                            player_name=p.player_name,
                            player_short_name=p.player_short_name,
                            position=position.get(p.player_id),
                            value=p.simulated.get(metric, 0.0),
                            observed=p.observed.effect.get(metric) if p.observed else None,
                            observed_absent=p.observed.n_absent if p.observed else None,
                            replacement_name=(
                                (r.player_short_name or r.player_name)
                                if p.replacement and (r := next(iter(p.replacement.likely), None))
                                else None
                            ),
                        )
                        for p in ranked[:TOP_N]
                    ],
                )
            )
        return TeamReportOut(
            team_id=team_id,
            min_minutes=MIN_MINUTES,
            sections=sections,
            key_link=self._key_link(attack, all_profiles),
            data_version=all_profiles[0].data_version,
        )

    @staticmethod
    def _key_link(
        attack: Sequence[RoleProfileOut], all_profiles: Sequence[RoleProfileOut]
    ) -> ReportLink | None:
        names = {p.player_id: _label(p) for p in all_profiles}
        candidates: list[tuple[float, str, str]] = []
        for p in attack:
            for link in p.top_links:
                first, second = sorted((p.player_id, link.player_id))
                candidates.append((-link.weight, first, second))
        if not candidates:
            return None
        neg_weight, a, b = min(candidates)  # en ağır; eşitlikte kimlik sırası
        weight = -neg_weight
        return ReportLink(
            source_id=a,
            source_name=names.get(a, a),
            target_id=b,
            target_name=names.get(b, b),
            passes=weight,
        )
