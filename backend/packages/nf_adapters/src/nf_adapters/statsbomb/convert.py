"""StatsBomb ham JSON → kanonik model. Saf fonksiyonlar: dosya veya ağ erişimi yok.

Olay → SPADL dönüşümü socceraction ile yapılır; koordinatlar 105x68 m, her takım soldan sağa
hücum eder. StatsBomb'da olay ve 360 konumları zaten olayı yapan takımın bakışındadır (soldan
sağa, 120x80, y aşağı doğru artar); kanonikte y = 0 hücum edenin sağ taç çizgisidir.
"""

import warnings
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

import pandas as pd
from socceraction.spadl import config as spadl_config
from socceraction.spadl import play_left_to_right
from socceraction.spadl.statsbomb import convert_to_actions

from nf_adapters.statsbomb.ids import external_ids, statsbomb_id
from nf_core import (
    PITCH_LENGTH,
    PITCH_WIDTH,
    Action,
    Appearance,
    Capability,
    Competition,
    FreezeFramePlayer,
    Match,
    MatchData,
    Player,
    Season,
    Team,
)

RawDict = Mapping[str, Any]

SB_LENGTH, SB_WIDTH = 120.0, 80.0
# Dönemlerin maç saatindeki normal başlangıcı (dakika) ve normal uzunluğu
_PERIOD_START = {1: 0, 2: 45, 3: 90, 4: 105}
_REGULAR_PERIOD_MINUTES = (45, 45, 15, 15)

# StatsBomb pozisyon kimliği → kaba rol (Wyscout `code2` ile aynı sözlük)
_COARSE_ROLE = {
    1: "GK",
    **dict.fromkeys(range(2, 9), "DF"),  # bekler, stoperler, kanat bekleri
    **dict.fromkeys((*range(9, 17), 18, 19, 20), "MD"),  # ön libero, merkez, kanat orta saha, 10
    **dict.fromkeys((17, 21, 22, 23, 24, 25), "FW"),  # kanat forvetleri, santrforlar
}


def to_competition(raw_match: RawDict) -> Competition:
    c = raw_match["competition"]
    return Competition(
        competition_id=statsbomb_id(c["competition_id"]),
        name=c["competition_name"],
        country=c.get("country_name"),
        external_ids=external_ids(c["competition_id"]),
    )


def to_season(raw_match: RawDict) -> Season:
    s = raw_match["season"]
    return Season(
        season_id=statsbomb_id(s["season_id"]),
        competition_id=statsbomb_id(raw_match["competition"]["competition_id"]),
        name=s["season_name"],
        external_ids=external_ids(s["season_id"]),
    )


def to_teams(raw_match: RawDict) -> list[Team]:
    return [
        Team(
            team_id=statsbomb_id(raw_match[f"{side}_team"][f"{side}_team_id"]),
            name=raw_match[f"{side}_team"][f"{side}_team_name"],
            external_ids=external_ids(raw_match[f"{side}_team"][f"{side}_team_id"]),
        )
        for side in ("home", "away")
    ]


def to_players(raw_lineups: Iterable[RawDict]) -> list[Player]:
    """Maçta sahaya çıkan oyuncular (pozisyon kaydı olmayan yedekler atlanır)."""
    return [
        Player(
            player_id=statsbomb_id(p["player_id"]),
            name=p["player_name"],
            short_name=p.get("player_nickname") or None,
            external_ids=external_ids(p["player_id"]),
        )
        for team in raw_lineups
        for p in team["lineup"]
        if p.get("positions")
    ]


def _home_away_ids(raw_match: RawDict) -> tuple[int, int]:
    return int(raw_match["home_team"]["home_team_id"]), int(raw_match["away_team"]["away_team_id"])


def to_match(raw_match: RawDict) -> Match:
    """Başlama saati sağlayıcıda saat dilimsiz (yerel); UTC işaretlenir."""
    home, away = _home_away_ids(raw_match)
    kickoff = None
    if raw_match.get("match_date"):
        clock = (raw_match.get("kick_off") or "00:00:00.000")[:8]
        kickoff = datetime.fromisoformat(f"{raw_match['match_date']}T{clock}").replace(tzinfo=UTC)
    return Match(
        match_id=statsbomb_id(raw_match["match_id"]),
        competition_id=statsbomb_id(raw_match["competition"]["competition_id"]),
        season_id=statsbomb_id(raw_match["season"]["season_id"]),
        home_team_id=statsbomb_id(home),
        away_team_id=statsbomb_id(away),
        kickoff=kickoff,
        home_score=raw_match.get("home_score"),
        away_score=raw_match.get("away_score"),
        external_ids=external_ids(raw_match["match_id"]),
    )


def _period_minutes(raw_events: Iterable[RawDict]) -> list[float]:
    """Her dönemin oynanan süresi (dakika), son olayın maç saatinden. Penaltılar hariç."""
    last: dict[int, float] = {}
    for e in raw_events:
        period = int(e["period"])
        if period in _PERIOD_START:
            clock = int(e["minute"]) + int(e["second"]) / 60
            last[period] = max(last.get(period, 0.0), clock - _PERIOD_START[period])
    return [last[p] for p in sorted(last) if last[p] > 0]


def _clock(text: str) -> float:
    minutes, seconds = text.split(":")
    return int(minutes) + int(seconds) / 60


def _expanded_minute(text: str, period: int, periods: Sequence[float]) -> float:
    """Maç saati ("MM:SS", dönem) → önceki dönemlerin uzatmalarını içeren maç dakikası."""
    period = min(max(period, 1), len(periods) or 1)
    within = _clock(text) - _PERIOD_START.get(period, 0)
    return sum(periods[: period - 1]) + max(within, 0.0)


def to_appearances(
    raw_match: RawDict, raw_lineups: Iterable[RawDict], raw_events: Iterable[RawDict]
) -> list[Appearance]:
    """Kadro pozisyon aralıklarından sahada kalınan dakika aralıkları ve kaba mevki."""
    periods = _period_minutes(raw_events)
    duration = round(sum(periods)) or sum(_REGULAR_PERIOD_MINUTES[:2])
    match_id = statsbomb_id(raw_match["match_id"])
    result: list[Appearance] = []
    for team in raw_lineups:
        for p in team["lineup"]:
            spans: list[tuple[float, float, int]] = []
            for pos in p.get("positions") or []:
                start = _expanded_minute(pos["from"], int(pos["from_period"]), periods)
                end = (
                    _expanded_minute(
                        pos["to"], int(pos["to_period"] or pos["from_period"]), periods
                    )
                    if pos.get("to")
                    else float(duration)
                )
                spans.append((start, max(start, end), int(pos["position_id"])))
            if not spans:
                continue
            minute_in = min(round(s) for s, _, _ in spans)
            minute_out = min(max(round(e) for _, e, _ in spans), duration)
            longest = max(spans, key=lambda s: s[1] - s[0])[2]
            result.append(
                Appearance(
                    match_id=match_id,
                    team_id=statsbomb_id(team["team_id"]),
                    player_id=statsbomb_id(p["player_id"]),
                    is_starter=any(
                        pos.get("start_reason") == "Starting XI" for pos in p["positions"]
                    ),
                    minute_in=min(minute_in, minute_out),
                    minute_out=minute_out,
                    position=_COARSE_ROLE.get(longest),
                )
            )
    return result


def _flatten(event: RawDict) -> dict[str, Any]:
    """`{id, name}` sözlükleri `<alan>_id/_name` olur, diğer sözlükler `extra`'ya girer
    (socceraction StatsBombLoader ile aynı biçim)."""
    flat: dict[str, Any] = {}
    extra: dict[str, Any] = {}
    for key, value in event.items():
        if isinstance(value, dict):
            if "id" in value and "name" in value:
                flat[f"{key}_id"] = value["id"]
                flat[f"{key}_name"] = value["name"]
            else:
                extra[key] = value
        else:
            flat[key] = value
    flat["extra"] = extra
    return flat


def _events_frame(raw_events: Sequence[RawDict], game_id: int) -> pd.DataFrame:
    df = pd.DataFrame(_flatten(e) for e in raw_events)
    for col in ("player_id", "location"):
        if col not in df:
            df[col] = None
    df["game_id"] = game_id
    df["timestamp"] = pd.to_timedelta(df["timestamp"])
    return df.rename(columns={"id": "event_id", "period": "period_id"})


def _clip(value: float, upper: float) -> float:
    return min(max(float(value), 0.0), upper)


def _player_or_none(value: Any) -> str | None:
    return None if value is None or pd.isna(value) else statsbomb_id(int(value))


def _fidelity(raw_match: RawDict, key: str) -> int:
    return int((raw_match.get("metadata") or {}).get(key) or 1)


def _spadl(raw_match: RawDict, raw_events: Sequence[RawDict]) -> pd.DataFrame:
    home, _ = _home_away_ids(raw_match)
    xy = _fidelity(raw_match, "xy_fidelity_version")
    shot = max(_fidelity(raw_match, "shot_fidelity_version"), xy)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)  # pandas fillna/downcast uyarıları
        spadl = convert_to_actions(
            _events_frame(raw_events, int(raw_match["match_id"])),
            home,
            xy_fidelity_version=xy,
            shot_fidelity_version=shot,
        )
    # socceraction SPADL'inde deplasman sağdan sola hücum eder; kanonikte her takım soldan sağa
    result: pd.DataFrame = play_left_to_right(spadl, home)
    return result


def _to_action(r: Mapping[Any, Any], match_id: str) -> Action:
    return Action(
        action_id=int(r["action_id"]),
        match_id=match_id,
        period_id=int(r["period_id"]),
        time_seconds=max(float(r["time_seconds"]), 0.0),
        team_id=statsbomb_id(int(r["team_id"])),
        player_id=_player_or_none(r["player_id"]),
        action_type=spadl_config.actiontypes[int(r["type_id"])],
        result=spadl_config.results[int(r["result_id"])],
        bodypart=spadl_config.bodyparts[int(r["bodypart_id"])],
        start_x=_clip(r["start_x"], PITCH_LENGTH),
        start_y=_clip(r["start_y"], PITCH_WIDTH),
        end_x=_clip(r["end_x"], PITCH_LENGTH),
        end_y=_clip(r["end_y"], PITCH_WIDTH),
    )


def to_freeze_frames(
    raw_frames: Iterable[RawDict], event_to_action: Mapping[str, int], match_id: str
) -> list[FreezeFramePlayer]:
    """360 kareleri → kanonik satırlar. Aksiyona dönüşmeyen olayların kareleri düşer."""
    rows: list[FreezeFramePlayer] = []
    for frame in raw_frames:
        action_id = event_to_action.get(frame["event_uuid"])
        if action_id is None:
            continue
        for p in frame.get("freeze_frame") or []:
            x, y = p["location"][:2]
            rows.append(
                FreezeFramePlayer(
                    match_id=match_id,
                    action_id=action_id,
                    teammate=bool(p["teammate"]),
                    actor=bool(p["actor"]),
                    keeper=bool(p["keeper"]),
                    x=_clip(x / SB_LENGTH * PITCH_LENGTH, PITCH_LENGTH),
                    y=_clip(PITCH_WIDTH - y / SB_WIDTH * PITCH_WIDTH, PITCH_WIDTH),
                )
            )
    return sorted(rows, key=lambda f: f.action_id)


def convert_match(
    raw_match: RawDict,
    raw_lineups: Sequence[RawDict],
    raw_events: Sequence[RawDict],
    raw_frames: Sequence[RawDict] = (),
) -> MatchData:
    """Tek maçın ham verisi → kanonik `MatchData` (adaptör sözleşmesi)."""
    match = to_match(raw_match)
    spadl = _spadl(raw_match, raw_events)
    records = spadl.to_dict("records")
    actions = [_to_action(r, match.match_id) for r in records]

    # Kare, olayın ilk aksiyonuna bağlanır (araya eklenen sürmelerin olay kimliği yoktur)
    event_to_action: dict[str, int] = {}
    for r in records:
        event_id = r.get("original_event_id")
        if isinstance(event_id, str):
            event_to_action.setdefault(event_id, int(r["action_id"]))
    frames = to_freeze_frames(raw_frames, event_to_action, match.match_id)

    caps = {Capability.EVENTS, Capability.LINEUPS}
    if frames:
        caps.add(Capability.FREEZE_FRAMES)
    return MatchData(
        match=match,
        capabilities=frozenset(caps),
        appearances=tuple(to_appearances(raw_match, raw_lineups, raw_events)),
        actions=tuple(actions),
        freeze_frames=tuple(frames),
    )
