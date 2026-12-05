"""Wyscout ham JSON → kanonik model. Saf fonksiyonlar: dosya veya ağ erişimi yok.

Olay → SPADL dönüşümü socceraction ile yapılır; koordinatlar 105x68 m, her takım soldan sağa
hücum eder.
"""

import re
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, date, datetime
from typing import Any

import pandas as pd
from socceraction.spadl import config as spadl_config
from socceraction.spadl import play_left_to_right
from socceraction.spadl.wyscout import convert_to_actions

from nf_adapters.wyscout.ids import external_ids, wyscout_id
from nf_core import (
    PITCH_LENGTH,
    PITCH_WIDTH,
    Action,
    Appearance,
    Capability,
    Competition,
    Match,
    MatchData,
    Player,
    Season,
    Team,
)

RawDict = Mapping[str, Any]

# Wyscout maç dönemi → SPADL period_id
WYSCOUT_PERIODS = {"1H": 1, "2H": 2, "E1": 3, "E2": 4, "P": 5}
# Normal süre uzunlukları (dakika): iki yarı + iki uzatma yarısı
_REGULAR_PERIOD_MINUTES = (45, 45, 15, 15)
_DEFAULT_MATCH_MINUTES = 90

_UNICODE_ESCAPE = re.compile(r"\\u([0-9a-fA-F]{4})")


def decode_text(text: str) -> str:
    """Wyscout JSON'undaki çift kaçışlı `\\uXXXX` dizilerini çözer."""
    return _UNICODE_ESCAPE.sub(lambda m: chr(int(m.group(1), 16)), text)


def to_competition(raw: RawDict) -> Competition:
    area = raw.get("area") or {}
    return Competition(
        competition_id=wyscout_id(raw["wyId"]),
        name=decode_text(raw["name"]),
        country=area.get("name"),
        external_ids=external_ids(raw["wyId"]),
    )


def to_season(season_id: int, competition_id: int, kickoffs: Iterable[datetime]) -> Season:
    """Sezon adı maç tarihlerinden türetilir: tek yıl → "2018", iki yıl → "2017/2018"."""
    years = sorted({k.year for k in kickoffs})
    name = str(years[0]) if len(years) == 1 else f"{years[0]}/{years[-1]}"
    return Season(
        season_id=wyscout_id(season_id),
        competition_id=wyscout_id(competition_id),
        name=name,
        external_ids=external_ids(season_id),
    )


def to_team(raw: RawDict) -> Team:
    return Team(
        team_id=wyscout_id(raw["wyId"]),
        name=decode_text(raw["name"]),
        external_ids=external_ids(raw["wyId"]),
    )


def to_player(raw: RawDict) -> Player:
    full = f"{raw.get('firstName', '')} {raw.get('lastName', '')}".strip()
    name = decode_text(full or raw.get("shortName", "") or str(raw["wyId"]))
    birth = raw.get("birthDate")
    short = decode_text(raw.get("shortName") or "").strip()
    return Player(
        player_id=wyscout_id(raw["wyId"]),
        name=name,
        short_name=short or None,
        birth_date=date.fromisoformat(birth) if birth else None,
        external_ids=external_ids(raw["wyId"]),
    )


def _team_side(raw_match: RawDict, side: str) -> RawDict:
    for team in raw_match["teamsData"].values():
        if team["side"] == side:
            return team  # type: ignore[no-any-return]
    raise ValueError(f"maçta '{side}' tarafı yok: {raw_match.get('wyId')}")


def parse_kickoff(raw_match: RawDict) -> datetime:
    return datetime.strptime(raw_match["dateutc"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)


def to_match(raw_match: RawDict) -> Match:
    home, away = _team_side(raw_match, "home"), _team_side(raw_match, "away")
    return Match(
        match_id=wyscout_id(raw_match["wyId"]),
        competition_id=wyscout_id(raw_match["competitionId"]),
        season_id=wyscout_id(raw_match["seasonId"]),
        home_team_id=wyscout_id(home["teamId"]),
        away_team_id=wyscout_id(away["teamId"]),
        kickoff=parse_kickoff(raw_match),
        home_score=int(home["score"]),
        away_score=int(away["score"]),
        external_ids=external_ids(raw_match["wyId"]),
    )


def _period_minutes(raw_events: Iterable[RawDict]) -> list[int]:
    """Her dönemin oynanan süresi (dakika), son olay zamanından. Penaltılar hariç."""
    last: dict[int, float] = {}
    for e in raw_events:
        period = WYSCOUT_PERIODS[e["matchPeriod"]]
        if period <= len(_REGULAR_PERIOD_MINUTES):
            last[period] = max(last.get(period, 0.0), float(e["eventSec"]))
    return [round(last[p] / 60) for p in sorted(last) if last[p] > 0]


def _expand_minute(minute: int, periods: Sequence[int]) -> int:
    """Wyscout'un normal süre dakikasını, önceki dönemlerin uzatmalarını ekleyerek genişletir."""
    expanded = minute
    for i, played in enumerate(periods[:-1]):
        if minute > sum(_REGULAR_PERIOD_MINUTES[: i + 1]):
            expanded += played - _REGULAR_PERIOD_MINUTES[i]
        else:
            break
    return expanded


def to_appearances(
    raw_match: RawDict,
    raw_events: Iterable[RawDict],
    roles: Mapping[int, str] | None = None,
) -> list[Appearance]:
    """İlk 11, oyuncu değişiklikleri ve kırmızı kartlardan sahada kalınan dakika aralıkları.

    `roles`: Wyscout oyuncu kimliği → genel rol (GK/DF/MD/FW); `position` alanına yazılır.
    """
    periods = _period_minutes(raw_events)
    duration = sum(periods) or _DEFAULT_MATCH_MINUTES
    roles = roles or {}
    match_id = wyscout_id(raw_match["wyId"])
    result: list[Appearance] = []

    for team in raw_match["teamsData"].values():
        formation = team.get("formation") or {}
        lineup = formation.get("lineup") or []
        bench = formation.get("bench") or []
        subs = formation.get("substitutions")
        subs = subs if isinstance(subs, list) else []

        # oyuncu → [giriş, çıkış, ilk 11 mi]
        spans: dict[int, list[Any]] = {p["playerId"]: [0, duration, True] for p in lineup}
        for sub in subs:
            minute = _expand_minute(int(sub["minute"]), periods)
            if sub["playerOut"] in spans:
                spans[sub["playerOut"]][1] = minute
            spans[sub["playerIn"]] = [minute, duration, False]
        for p in (*lineup, *bench):
            red = int(p.get("redCards") or 0)
            if red and p["playerId"] in spans:
                span = spans[p["playerId"]]
                span[1] = min(span[1], _expand_minute(red, periods))

        for pid, (minute_in, minute_out, starter) in spans.items():
            minute_out = min(minute_out, duration)
            result.append(
                Appearance(
                    match_id=match_id,
                    team_id=wyscout_id(team["teamId"]),
                    player_id=wyscout_id(pid),
                    is_starter=starter,
                    minute_in=min(minute_in, minute_out),
                    minute_out=minute_out,
                    position=roles.get(pid),
                )
            )
    return result


def _int_or_zero(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _events_frame(raw_events: Iterable[RawDict]) -> pd.DataFrame:
    """Ham olaylar → socceraction'ın beklediği Wyscout olay tablosu."""
    return pd.DataFrame(
        [
            {
                "event_id": e["id"],
                "game_id": e["matchId"],
                "period_id": WYSCOUT_PERIODS[e["matchPeriod"]],
                "milliseconds": float(e["eventSec"]) * 1000,
                "team_id": e["teamId"],
                "player_id": e["playerId"],
                "type_id": _int_or_zero(e.get("eventId")),
                "type_name": e.get("eventName", ""),
                "subtype_id": _int_or_zero(e.get("subEventId")),
                "subtype_name": e.get("subEventName", ""),
                "positions": e["positions"],
                "tags": e["tags"],
            }
            for e in raw_events
        ]
    )


def _clip(value: float, upper: float) -> float:
    return min(max(float(value), 0.0), upper)


def _player_or_none(value: Any) -> str | None:
    pid = _int_or_zero(value) if not pd.isna(value) else 0
    return wyscout_id(pid) if pid else None


def to_actions(raw_events: Sequence[RawDict], *, match_id: str, home_team_id: int) -> list[Action]:
    """Ham olaylar → SPADL aksiyonları (socceraction) → kanonik `Action` listesi."""
    if not raw_events:
        return []
    spadl = convert_to_actions(_events_frame(raw_events), home_team_id)
    # socceraction SPADL'inde deplasman sağdan sola hücum eder; kanonikte her takım soldan sağa
    spadl = play_left_to_right(spadl, home_team_id)
    return [
        Action(
            action_id=int(r["action_id"]),
            match_id=match_id,
            period_id=int(r["period_id"]),
            time_seconds=max(float(r["time_seconds"]), 0.0),
            team_id=wyscout_id(int(r["team_id"])),
            player_id=_player_or_none(r["player_id"]),
            action_type=spadl_config.actiontypes[int(r["type_id"])],
            result=spadl_config.results[int(r["result_id"])],
            bodypart=spadl_config.bodyparts[int(r["bodypart_id"])],
            start_x=_clip(r["start_x"], PITCH_LENGTH),
            start_y=_clip(r["start_y"], PITCH_WIDTH),
            end_x=_clip(r["end_x"], PITCH_LENGTH),
            end_y=_clip(r["end_y"], PITCH_WIDTH),
        )
        for r in spadl.to_dict("records")
    ]


def convert_match(
    raw_match: RawDict,
    raw_events: Sequence[RawDict],
    roles: Mapping[int, str] | None = None,
) -> MatchData:
    """Tek maçın ham verisi → kanonik `MatchData` (adaptör sözleşmesi)."""
    match = to_match(raw_match)
    home_team_id = int(_team_side(raw_match, "home")["teamId"])
    appearances = to_appearances(raw_match, raw_events, roles)
    actions = to_actions(raw_events, match_id=match.match_id, home_team_id=home_team_id)
    appearances += _repair_missing_appearances(appearances, actions, raw_events, roles)
    return MatchData(
        match=match,
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=tuple(appearances),
        actions=tuple(actions),
    )


def _repair_missing_appearances(
    appearances: Sequence[Appearance],
    actions: Sequence[Action],
    raw_events: Iterable[RawDict],
    roles: Mapping[int, str] | None,
) -> list[Appearance]:
    """Wyscout ham verisinde bazı oyuncu değişiklikleri eksik (Premier Lig 17/18: 5/380 maç).

    Aksiyon yapıp kadroda görünmeyen oyuncuya, ilk aksiyon dakikasından maç sonuna kadar
    yedek kaydı açılır. Böylece "aksiyonu olan her oyuncunun kadro kaydı var" sözleşmesi korunur.
    """
    periods = _period_minutes(raw_events)
    duration = sum(periods) or _DEFAULT_MATCH_MINUTES
    known = {(a.team_id, a.player_id) for a in appearances}
    first_minute: dict[tuple[str, str], int] = {}
    for act in actions:
        if act.player_id is None or (act.team_id, act.player_id) in known:
            continue
        offset = sum(periods[: act.period_id - 1])
        minute = min(offset + int(act.time_seconds // 60), duration)
        key = (act.team_id, act.player_id)
        first_minute[key] = min(first_minute.get(key, minute), minute)

    roles = roles or {}
    return [
        Appearance(
            match_id=actions[0].match_id,
            team_id=team_id,
            player_id=player_id,
            is_starter=False,
            minute_in=minute,
            minute_out=duration,
            position=roles.get(int(player_id.split(":")[1])),
        )
        for (team_id, player_id), minute in sorted(first_minute.items())
    ]
