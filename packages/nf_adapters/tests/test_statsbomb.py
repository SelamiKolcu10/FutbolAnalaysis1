"""Sentetik mini StatsBomb maçı (gerçek ham JSON biçiminde, gerçek veri değil).

Ev sahibi 1: 11 ilk 11 (70. dk'ya kadar 10 numara, sonra santrfor), 12 ilk 11 → 60:00'da çıkar,
13 girer, 14 yedekte kalır. Deplasman 2: 21 santrfor, 22 kaleci 50:00'da kırmızı kart.
1. yarı 46 dk, 2. yarı 48 dk (son olay 93:00) → maç 94 dk.
"""

from typing import Any

import pytest

from nf_adapters.statsbomb.convert import (
    convert_match,
    to_appearances,
    to_competition,
    to_match,
    to_players,
    to_season,
    to_teams,
)
from nf_adapters.statsbomb.download import match_files
from nf_adapters.statsbomb.license import OPEN_DATA_LICENSE
from nf_core import Capability

RAW_MATCH: dict[str, Any] = {
    "match_id": 100,
    "match_date": "2024-04-06",
    "kick_off": "15:30:00.000",
    "competition": {"competition_id": 9, "country_name": "Germany", "competition_name": "Liga"},
    "season": {"season_id": 281, "season_name": "2023/2024"},
    "home_team": {"home_team_id": 1, "home_team_name": "Home FC"},
    "away_team": {"away_team_id": 2, "away_team_name": "Away FC"},
    "home_score": 0,
    "away_score": 1,
    "metadata": {"xy_fidelity_version": "2", "shot_fidelity_version": "2"},
}


def _pos(pid: int, name: str, start: str, end: str | None, p0: int, p1: int | None, reason: str):
    return {
        "position_id": pid,
        "position": name,
        "from": start,
        "to": end,
        "from_period": p0,
        "to_period": p1,
        "start_reason": reason,
        "end_reason": "x",
    }


def _player(pid: int, name: str, positions: list[dict[str, Any]], nick: str | None = None):
    return {"player_id": pid, "player_name": name, "player_nickname": nick, "positions": positions}


XI, SUB = "Starting XI", "Substitution - On (Tactical)"
RAW_LINEUPS: list[dict[str, Any]] = [
    {
        "team_id": 1,
        "team_name": "Home FC",
        "lineup": [
            _player(
                11,
                "Ali Veli",
                [
                    _pos(19, "Center Attacking Midfield", "00:00", "70:00", 1, 2, XI),
                    _pos(23, "Center Forward", "70:00", None, 2, None, "Tactical Shift"),
                ],
                nick="Ali",
            ),
            _player(12, "Bora Can", [_pos(3, "Right Center Back", "00:00", "60:00", 1, 2, XI)]),
            _player(
                13, "Cem Er", [_pos(10, "Center Defensive Midfield", "60:00", None, 2, None, SUB)]
            ),
            _player(14, "Deniz Su", []),
        ],
    },
    {
        "team_id": 2,
        "team_name": "Away FC",
        "lineup": [
            _player(21, "Emre Ok", [_pos(23, "Center Forward", "00:00", None, 1, None, XI)]),
            _player(22, "Fatih Göz", [_pos(1, "Goalkeeper", "00:00", "50:00", 1, 2, XI)]),
        ],
    },
]


def _event(
    eid: str, period: int, minute: int, second: int, type_name: str, team: int, **kw: Any
) -> dict[str, Any]:
    in_period = minute * 60 + second - (0 if period == 1 else 45 * 60)
    return {
        "id": eid,
        "index": 0,
        "period": period,
        "timestamp": f"00:{in_period // 60:02d}:{in_period % 60:02d}.000",
        "minute": minute,
        "second": second,
        "type": {"id": 0, "name": type_name},
        "possession": 1,
        "possession_team": {"id": team, "name": "t"},
        "play_pattern": {"id": 1, "name": "Regular Play"},
        "team": {"id": team, "name": "t"},
        "duration": 0.0,
        **kw,
    }


def _pass(eid: str, period: int, minute: int, team: int, player: int, start, end) -> dict:
    return _event(
        eid,
        period,
        minute,
        0,
        "Pass",
        team,
        player={"id": player, "name": "p"},
        location=list(start),
        **{"pass": {"end_location": list(end), "body_part": {"id": 40, "name": "Right Foot"}}},
    )


RAW_EVENTS: list[dict[str, Any]] = [
    _event("s1", 1, 0, 0, "Starting XI", 1),
    _event("s2", 1, 0, 0, "Starting XI", 2),
    _pass("e1", 1, 1, 1, 11, (60.0, 40.0), (70.0, 20.0)),
    _event(
        "r1", 1, 1, 1, "Ball Receipt*", 1, player={"id": 12, "name": "p"}, location=[70.0, 20.0]
    ),
    _pass("e2", 1, 10, 2, 21, (100.0, 70.0), (110.0, 40.0)),
    _event(
        "e3",
        2,
        80,
        0,
        "Shot",
        2,
        player={"id": 21, "name": "p"},
        location=[110.0, 40.0],
        shot={
            "end_location": [120.0, 40.0, 1.0],
            "outcome": {"id": 97, "name": "Goal"},
            "body_part": {"id": 40, "name": "Right Foot"},
            "type": {"id": 87, "name": "Open Play"},
        },
    ),
    _event("h1", 1, 46, 0, "Half End", 1),
    _event("h2", 2, 93, 0, "Half End", 1),
]


def _ff(teammate: bool, actor: bool, keeper: bool, loc: tuple[float, float]) -> dict[str, Any]:
    return {"teammate": teammate, "actor": actor, "keeper": keeper, "location": list(loc)}


RAW_FRAMES: list[dict[str, Any]] = [
    {
        "event_uuid": "e1",
        "visible_area": [],
        "freeze_frame": [
            _ff(True, True, False, (60.0, 40.0)),
            _ff(True, False, False, (30.0, 40.0)),
            _ff(False, False, True, (118.0, 40.0)),
        ],
    },
    {
        "event_uuid": "e2",
        "visible_area": [],
        "freeze_frame": [_ff(True, True, False, (100.0, 70.0))],
    },
    # aksiyona dönüşmeyen olayın karesi düşer
    {
        "event_uuid": "r1",
        "visible_area": [],
        "freeze_frame": [_ff(True, True, False, (70.0, 20.0))],
    },
]


def test_metadata_entities() -> None:
    comp, season = to_competition(RAW_MATCH), to_season(RAW_MATCH)
    assert (comp.competition_id, comp.name, comp.country) == ("statsbomb:9", "Liga", "Germany")
    assert (season.season_id, season.competition_id, season.name) == (
        "statsbomb:281",
        "statsbomb:9",
        "2023/2024",
    )
    assert [t.team_id for t in to_teams(RAW_MATCH)] == ["statsbomb:1", "statsbomb:2"]
    m = to_match(RAW_MATCH)
    assert (m.home_team_id, m.away_team_id, m.home_score, m.away_score) == (
        "statsbomb:1",
        "statsbomb:2",
        0,
        1,
    )
    assert m.kickoff is not None and (m.kickoff.hour, m.kickoff.minute) == (15, 30)


def test_players_skip_unused_substitutes() -> None:
    players = {p.player_id: p for p in to_players(RAW_LINEUPS)}
    assert "statsbomb:14" not in players
    assert players["statsbomb:11"].name == "Ali Veli"
    assert players["statsbomb:11"].short_name == "Ali"
    assert players["statsbomb:12"].short_name is None


def test_appearances_use_expanded_match_minutes() -> None:
    apps = {a.player_id: a for a in to_appearances(RAW_MATCH, RAW_LINEUPS, RAW_EVENTS)}
    assert "statsbomb:14" not in apps
    span = {p: (a.minute_in, a.minute_out, a.is_starter) for p, a in apps.items()}
    assert span["statsbomb:11"] == (0, 94, True)
    assert span["statsbomb:12"] == (0, 61, True)  # 60:00 → 46 + 15
    assert span["statsbomb:13"] == (61, 94, False)
    assert span["statsbomb:22"] == (0, 51, True)  # kırmızı kart 50:00 → 46 + 5


def test_position_is_longest_played_coarse_role() -> None:
    apps = {a.player_id: a.position for a in to_appearances(RAW_MATCH, RAW_LINEUPS, RAW_EVENTS)}
    # 11: 10 numarada 71 dk, santrforda 23 dk → orta saha
    assert apps == {
        "statsbomb:11": "MD",
        "statsbomb:12": "DF",
        "statsbomb:13": "MD",
        "statsbomb:21": "FW",
        "statsbomb:22": "GK",
    }


def test_actions_every_team_attacks_left_to_right() -> None:
    md = convert_match(RAW_MATCH, RAW_LINEUPS, RAW_EVENTS, RAW_FRAMES)
    by_type = {(a.team_id, a.action_type): a for a in md.actions}
    home_pass = by_type[("statsbomb:1", "pass")]
    assert home_pass.start_x == pytest.approx(52.5, abs=0.1)
    assert home_pass.start_y == pytest.approx(34.0, abs=0.1)
    away_pass = by_type[("statsbomb:2", "pass")]
    # StatsBomb y = 70 (alt, hücum edenin sağı) → kanonik y küçük (sağ taç çizgisine yakın)
    assert away_pass.start_x == pytest.approx(87.5, abs=0.1)
    assert away_pass.start_y == pytest.approx(8.5, abs=0.1)
    shot = by_type[("statsbomb:2", "shot")]
    assert shot.start_x > 90 and shot.result == "success"
    assert all(a.match_id == "statsbomb:100" for a in md.actions)


def test_freeze_frames_attach_to_their_action() -> None:
    md = convert_match(RAW_MATCH, RAW_LINEUPS, RAW_EVENTS, RAW_FRAMES)
    assert Capability.FREEZE_FRAMES in md.capabilities
    assert len(md.freeze_frames) == 4  # r1 karesi düştü
    actions = {a.action_id: a for a in md.actions}
    for f in md.freeze_frames:
        if f.actor:
            act = actions[f.action_id]
            assert (f.x, f.y) == pytest.approx((act.start_x, act.start_y), abs=0.1)
    keeper = next(f for f in md.freeze_frames if f.keeper)
    assert not keeper.teammate and keeper.x == pytest.approx(103.25)


def test_match_without_360_has_no_freeze_frame_capability() -> None:
    md = convert_match(RAW_MATCH, RAW_LINEUPS, RAW_EVENTS, [])
    assert Capability.FREEZE_FRAMES not in md.capabilities and md.freeze_frames == ()
    assert {Capability.EVENTS, Capability.LINEUPS} <= md.capabilities


def test_license_is_cautious() -> None:
    assert not OPEN_DATA_LICENSE.commercial_use and not OPEN_DATA_LICENSE.redistribution
    assert OPEN_DATA_LICENSE.attribution


def test_download_paths() -> None:
    assert match_files(7, with_360=False) == ["events/7.json", "lineups/7.json"]
    assert match_files(7, with_360=True)[-1] == "three-sixty/7.json"
