"""Maç sonrası raporları (Faz 7c): sonuç katmanındaki `match_reports` koleksiyonu
(`nf_pipelines.build_profiles`, motor `nf_engines.match_report`).

Betimseldir: göstergeler takımın kendi sezon tabanına göre sapma (z); |z| ≥ 1,5 "dikkat çeken".
"""

from typing import Any

from pydantic import BaseModel

from nf_storage.protocols import ResultStore

COLLECTION = "match_reports"


class IndicatorOut(BaseModel):
    key: str
    value: float
    season_mean: float | None
    season_sd: float | None
    z: float | None
    n_matches: int


class StandoutOut(BaseModel):
    player_id: str
    player_name: str
    player_short_name: str | None = None
    xt: float
    passes: int


class WindowOut(BaseModel):
    start: int  # genişletilmiş dakika
    end: int | None  # None = 90+ (uzatmalar)
    xt: float
    passes: int


class TeamMatchReportOut(BaseModel):
    team_id: str
    team_name: str
    home: bool
    goals_for: int | None
    goals_against: int | None
    indicators: list[IndicatorOut]
    notable: list[str]
    standouts: list[StandoutOut]
    hub_player_id: str | None
    hub_player_name: str | None
    windows: list[WindowOut] = []  # maç içi akış (rapor 1.1.0+)


class MatchReportOut(BaseModel):
    match_id: str
    competition_id: str
    kickoff: str | None
    home: TeamMatchReportOut
    away: TeamMatchReportOut
    data_version: str
    algorithm_version: str


class MatchSummaryOut(BaseModel):
    match_id: str
    kickoff: str | None
    opponent_id: str
    opponent_name: str
    home: bool
    goals_for: int | None
    goals_against: int | None
    notable_count: int  # takımın dikkat çeken gösterge sayısı


def _team(row: dict[str, Any]) -> TeamMatchReportOut:
    fields = {k: row.get(k) for k in TeamMatchReportOut.model_fields}
    fields["windows"] = row.get("windows") or []
    return TeamMatchReportOut.model_validate(fields)


class MatchService:
    def __init__(self, store: ResultStore) -> None:
        self.store = store

    def team_matches(self, team_id: str) -> list[MatchSummaryOut]:
        """Takımın raporlu maçları, yeniden eskiye."""
        rows = self.store.read(COLLECTION, {"team_id": team_id})
        summaries = [
            MatchSummaryOut(
                match_id=r["match_id"],
                kickoff=r.get("kickoff"),
                opponent_id=r["opponent_id"],
                opponent_name=r["opponent_name"],
                home=r["home"],
                goals_for=r.get("goals_for"),
                goals_against=r.get("goals_against"),
                notable_count=len(r.get("notable") or []),
            )
            for r in rows
        ]
        return sorted(summaries, key=lambda s: (s.kickoff or "", s.match_id), reverse=True)

    def match_report(self, match_id: str) -> MatchReportOut | None:
        rows = self.store.read(COLLECTION, {"match_id": match_id})
        home = next((r for r in rows if r["home"]), None)
        away = next((r for r in rows if not r["home"]), None)
        if home is None or away is None:
            return None
        return MatchReportOut(
            match_id=match_id,
            competition_id=home["competition_id"],
            kickoff=home.get("kickoff"),
            home=_team(home),
            away=_team(away),
            data_version=home["data_version"],
            algorithm_version=home["algorithm_version"],
        )
