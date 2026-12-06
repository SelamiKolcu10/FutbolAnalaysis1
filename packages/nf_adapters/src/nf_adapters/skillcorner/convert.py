"""SkillCorner ham verisi (maç üst verisi + takip kareleri) → kanonik varlıklar.

Takip koordinatları sağlayıcıda saha merkezli metredir (x uzun kenar, y kısa kenar). Kanonik maç
çerçevesi: ev sahibi iki dönemde de soldan sağa hücum eder (`home_team_side` ile 180° döndürülür),
y = 0 ev sahibinin sağ taç çizgisi (standart eksen varsayımı: +y, +x yönüne hücum edenin solu),
saha 105 × 68'e ölçeklenir, dışarı taşan tahmini konumlar kenara sıkıştırılır.
"""

from collections.abc import Iterable, Sequence
from datetime import datetime
from typing import Any

from nf_adapters.skillcorner.ids import external_ids, skillcorner_id
from nf_core import (
    PITCH_LENGTH,
    PITCH_WIDTH,
    Appearance,
    Capability,
    Competition,
    Match,
    MatchData,
    Player,
    Season,
    Team,
    TrackingPoint,
)

RawDict = dict[str, Any]

PROVIDER_FPS = 10
LEFT_TO_RIGHT = "left_to_right"
# player_role.position_group → kaba mevki (GK yalnız "Other" grubunda kısaltmayla ayrılır)
_COARSE = {
    "Central Defender": "DF",
    "Full Back": "DF",
    "Midfield": "MD",
    "Wide Attacker": "FW",
    "Center Forward": "FW",
}


def to_competition(meta: RawDict) -> Competition:
    c = meta["competition_edition"]["competition"]
    return Competition(
        competition_id=skillcorner_id(c["id"]),
        name=c["name"],
        country=c.get("area"),
        external_ids=external_ids(c["id"]),
    )


def to_season(meta: RawDict) -> Season:
    s = meta["competition_edition"]["season"]
    c = meta["competition_edition"]["competition"]
    return Season(
        season_id=skillcorner_id(s["id"]),
        competition_id=skillcorner_id(c["id"]),
        name=s["name"],
        external_ids=external_ids(s["id"]),
    )


def to_teams(meta: RawDict) -> list[Team]:
    return [
        Team(
            team_id=skillcorner_id(meta[side]["id"]),
            name=meta[side].get("name") or meta[side]["short_name"],
            external_ids=external_ids(meta[side]["id"]),
        )
        for side in ("home_team", "away_team")
    ]


def _stints(p: RawDict) -> list[RawDict]:
    """Oyuncunun sahada kaldığı aralıklar: `sequences` (varsa; birden çok giriş-çıkış) yoksa
    `by_period` (maçlar arasında sağlayıcı biçimi değişiyor). Her öğede dönem adı `name` ya da
    `period` alanında ("period_1")."""
    played = p.get("playing_time") or {}
    stints: list[RawDict] = played.get("sequences") or played.get("by_period") or []
    return stints


def _period_no(stint: RawDict) -> int:
    return int(str(stint.get("period") or stint["name"]).split("_")[1])


def _played(p: RawDict) -> bool:
    return bool(_stints(p))


def to_players(meta: RawDict) -> list[Player]:
    """Maçta sahaya çıkan oyuncular."""
    return [
        Player(
            player_id=skillcorner_id(p["id"]),
            name=" ".join(f"{p.get('first_name', '')} {p.get('last_name', '')}".split()),
            short_name=p.get("short_name") or None,
            external_ids=external_ids(p["id"]),
        )
        for p in meta["players"]
        if _played(p)
    ]


def to_match(meta: RawDict) -> Match:
    c = meta["competition_edition"]
    kickoff = datetime.fromisoformat(meta["date_time"]) if meta.get("date_time") else None
    return Match(
        match_id=skillcorner_id(meta["id"]),
        competition_id=skillcorner_id(c["competition"]["id"]),
        season_id=skillcorner_id(c["season"]["id"]),
        home_team_id=skillcorner_id(meta["home_team"]["id"]),
        away_team_id=skillcorner_id(meta["away_team"]["id"]),
        kickoff=kickoff,
        home_score=meta.get("home_team_score"),
        away_score=meta.get("away_team_score"),
        external_ids=external_ids(meta["id"]),
    )


def _periods(meta: RawDict) -> dict[int, tuple[int, int]]:
    return {
        int(p["period"]): (int(p["start_frame"]), int(p["end_frame"]))
        for p in meta["match_periods"]
    }


def _expanded_minute(frame: int, period: int, periods: dict[int, tuple[int, int]]) -> float:
    """Kare → önceki dönemlerin oynanan süresini içeren maç dakikası."""
    before = sum((e - s) for p, (s, e) in periods.items() if p < period)
    return (before + frame - periods[period][0]) / PROVIDER_FPS / 60


def _position(p: RawDict) -> str | None:
    role = p.get("player_role") or {}
    if role.get("acronym") == "GK":
        return "GK"
    return _COARSE.get(role.get("position_group", ""))


def to_appearances(meta: RawDict) -> list[Appearance]:
    periods = _periods(meta)
    match_id = skillcorner_id(meta["id"])
    result = []
    for p in meta["players"]:
        if not _played(p):
            continue
        spans = [
            (
                _expanded_minute(int(s["start_frame"]), _period_no(s), periods),
                _expanded_minute(int(s["end_frame"]), _period_no(s), periods),
            )
            for s in _stints(p)
        ]
        minute_in = round(min(a for a, _ in spans))
        minute_out = max(round(max(b for _, b in spans)), minute_in)
        result.append(
            Appearance(
                match_id=match_id,
                team_id=skillcorner_id(p["team_id"]),
                player_id=skillcorner_id(p["id"]),
                is_starter=p.get("start_time") == "00:00:00",
                minute_in=minute_in,
                minute_out=minute_out,
                position=_position(p),
            )
        )
    return result


def _clip(value: float, upper: float) -> float:
    return min(max(value, 0.0), upper)


def to_tracking(meta: RawDict, frames: Iterable[RawDict], *, fps: int = 1) -> list[TrackingPoint]:
    """Takip kareleri → kanonik satırlar, `fps` hızında örneklenmiş (dönem başından her
    `10 / fps`. kare)."""
    if PROVIDER_FPS % fps:
        raise ValueError(f"fps {PROVIDER_FPS}'un böleni olmalı: {fps}")
    step = PROVIDER_FPS // fps
    periods = _periods(meta)
    length, width = float(meta["pitch_length"]), float(meta["pitch_width"])
    sides: Sequence[str] = meta.get("home_team_side") or []
    match_id = skillcorner_id(meta["id"])
    team_of = {p["id"]: skillcorner_id(p["team_id"]) for p in meta["players"]}
    groups = {
        "home team": skillcorner_id(meta["home_team"]["id"]),
        "away team": skillcorner_id(meta["away_team"]["id"]),
    }
    result: list[TrackingPoint] = []
    for f in frames:
        period = f.get("period")
        if period is None or int(period) not in periods:
            continue
        period = int(period)
        start = periods[period][0]
        frame = int(f["frame"])
        if frame < start or (frame - start) % step:
            continue
        sign = 1.0 if period > len(sides) or sides[period - 1] == LEFT_TO_RIGHT else -1.0

        def to_xy(x: float, y: float, sign: float = sign) -> tuple[float, float]:
            return (
                _clip((sign * x + length / 2) * PITCH_LENGTH / length, PITCH_LENGTH),
                _clip((sign * y + width / 2) * PITCH_WIDTH / width, PITCH_WIDTH),
            )

        common = {
            "match_id": match_id,
            "frame": frame,
            "period_id": period,
            "time_seconds": (frame - start) / PROVIDER_FPS,
            "possession_team_id": groups.get((f.get("possession") or {}).get("group") or ""),
        }
        ball = f.get("ball_data") or {}
        if ball.get("x") is not None and ball.get("y") is not None:
            bx, by = to_xy(float(ball["x"]), float(ball["y"]))
            result.append(
                TrackingPoint(
                    **common,
                    player_id=None,
                    team_id=None,
                    x=bx,
                    y=by,
                    detected=bool(ball.get("is_detected")),
                )
            )
        for p in f.get("player_data") or []:
            if p.get("x") is None or p.get("y") is None or p.get("player_id") not in team_of:
                continue
            px, py = to_xy(float(p["x"]), float(p["y"]))
            result.append(
                TrackingPoint(
                    **common,
                    player_id=skillcorner_id(p["player_id"]),
                    team_id=team_of[p["player_id"]],
                    x=px,
                    y=py,
                    detected=bool(p.get("is_detected")),
                )
            )
    return result


def convert_match(meta: RawDict, frames: Iterable[RawDict], *, fps: int = 1) -> MatchData:
    appearances = to_appearances(meta)
    tracking = to_tracking(meta, frames, fps=fps)
    # kadroda olmayan (oynamadı görünen) oyuncu satırları kadro sözleşmesini bozmasın
    lineup = {a.player_id for a in appearances}
    tracking = [t for t in tracking if t.player_id is None or t.player_id in lineup]
    caps = {Capability.LINEUPS}
    if tracking:
        caps.add(Capability.TRACKING)
    return MatchData(
        match=to_match(meta),
        capabilities=frozenset(caps),
        appearances=tuple(appearances),
        tracking=tuple(tracking),
    )
