"""Sentetik mini Wyscout maçı (gerçek ham JSON biçiminde, gerçek veri değil).

Ev sahibi takım 1: ilk 11 = 11, 12, 13; 60. dakikada 12 çıkar, 14 girer.
Deplasman takım 2: ilk 11 = 21, 22; 22, 80. dakikada kırmızı kart görür; 23 yedekte kalır.
1. yarı 46 dk (son olay 2760. sn), 2. yarı 45 dk (son olay 2700. sn) → maç 91 dk.
"""

from typing import Any

import pytest

RawEvent = dict[str, Any]


def _player(pid: int, red: str = "0") -> dict[str, Any]:
    return {"playerId": pid, "ownGoals": "0", "redCards": red, "goals": "0", "yellowCards": "0"}


def _event(
    eid: int,
    team: int,
    player: int,
    period: str,
    sec: float,
    start: tuple[int, int],
    end: tuple[int, int],
    *,
    event_id: int = 8,
    event_name: str = "Pass",
    sub_id: int = 85,
    sub_name: str = "Simple pass",
    tags: tuple[int, ...] = (1801,),
) -> RawEvent:
    return {
        "eventId": event_id,
        "subEventName": sub_name,
        "tags": [{"id": t} for t in tags],
        "playerId": player,
        "positions": [{"y": start[1], "x": start[0]}, {"y": end[1], "x": end[0]}],
        "matchId": 1000,
        "eventName": event_name,
        "teamId": team,
        "matchPeriod": period,
        "eventSec": sec,
        "subEventId": sub_id,
        "id": eid,
    }


@pytest.fixture
def raw_match() -> dict[str, Any]:
    return {
        "status": "Played",
        "gameweek": 1,
        "seasonId": 181150,
        "dateutc": "2017-08-11 18:45:00",
        "wyId": 1000,
        "label": "Home - Away, 1 - 0",
        "duration": "Regular",
        "competitionId": 364,
        "teamsData": {
            "1": {
                "side": "home",
                "teamId": 1,
                "score": 1,
                "hasFormation": 1,
                "formation": {
                    "lineup": [_player(11), _player(12), _player(13)],
                    "bench": [_player(14)],
                    "substitutions": [{"playerIn": 14, "playerOut": 12, "minute": 60}],
                },
            },
            "2": {
                "side": "away",
                "teamId": 2,
                "score": 0,
                "hasFormation": 1,
                "formation": {
                    "lineup": [_player(21), _player(22, red="80")],
                    "bench": [_player(23)],
                    "substitutions": "null",
                },
            },
        },
    }


@pytest.fixture
def raw_events() -> list[RawEvent]:
    return [
        _event(1, 1, 11, "1H", 2.0, (50, 50), (40, 60)),
        _event(2, 1, 13, "1H", 5.0, (40, 60), (70, 30)),
        _event(
            3,
            1,
            11,
            "1H",
            9.0,
            (88, 50),
            (100, 50),
            event_id=10,
            event_name="Shot",
            sub_id=100,
            sub_name="Shot",
            tags=(101, 1801),
        ),
        _event(4, 2, 21, "1H", 30.0, (10, 50), (30, 40)),
        _event(5, 2, 22, "1H", 33.0, (30, 40), (60, 20), tags=(1802,)),
        _event(6, 1, 12, "1H", 2760.0, (40, 50), (45, 55)),
        _event(7, 1, 14, "2H", 10.0, (50, 50), (60, 50)),
        _event(8, 2, 21, "2H", 2700.0, (30, 30), (40, 30)),
    ]
