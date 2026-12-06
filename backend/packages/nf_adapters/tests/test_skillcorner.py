"""SkillCorner adaptörü: sentetik ham maçla yön, ölçek, örnekleme ve kadro."""

from typing import Any

import pytest

from nf_adapters.skillcorner.convert import convert_match, to_appearances, to_match
from nf_adapters.skillcorner.download import parse_lfs_pointer
from nf_core import Capability


def _player(
    pid: int,
    team: int,
    group: str,
    acronym: str,
    seqs: list[tuple[int, int, int]],
    start: str = "00:00:00",
) -> dict[str, Any]:
    return {
        "id": pid,
        "team_id": team,
        "first_name": f"Ad{pid} ",
        "last_name": "Soyad",
        "short_name": f"A. {pid}",
        "birthday": "2000-01-01",
        "start_time": start,
        "player_role": {"position_group": group, "acronym": acronym},
        "playing_time": None
        if not seqs
        else {
            "sequences": [
                {"period": f"period_{p}", "start_frame": a, "end_frame": b} for p, a, b in seqs
            ]
        },
    }


META: dict[str, Any] = {
    "id": 7,
    "date_time": "2024-11-23T06:00:00Z",
    "home_team": {"id": 1, "name": "Ev FC", "short_name": "Ev"},
    "away_team": {"id": 2, "name": "Konuk FC", "short_name": "Konuk"},
    "home_team_score": 2,
    "away_team_score": 1,
    "pitch_length": 100,
    "pitch_width": 60,
    "home_team_side": ["left_to_right", "right_to_left"],
    "competition_edition": {
        "competition": {"id": 61, "name": "A-League", "area": "AUS"},
        "season": {"id": 95, "name": "2024/2025"},
    },
    "match_periods": [
        {"period": 1, "start_frame": 10, "end_frame": 27010},  # 45 dk
        {"period": 2, "start_frame": 30000, "end_frame": 57000},  # 45 dk
    ],
    "players": [
        _player(11, 1, "Other", "GK", [(1, 10, 27010), (2, 30000, 57000)]),
        _player(12, 1, "Center Forward", "CF", [(1, 10, 27010), (2, 30000, 39000)]),
        _player(13, 1, "Midfield", "AM", [(2, 39000, 57000)], start="01:00:00"),
        _player(21, 2, "Central Defender", "LCB", [(1, 10, 27010), (2, 30000, 57000)]),
        _player(22, 2, "Other", "SUB", []),  # oynamadı
        {  # bazı maçlarda `sequences` yok, yalnız `by_period`
            **_player(23, 2, "Full Back", "RB", []),
            "start_time": "00:30:00",
            "playing_time": {
                "by_period": [{"name": "period_1", "start_frame": 18010, "end_frame": 27010}]
            },
        },
    ],
}


def _frame(
    frame: int,
    period: int,
    players: list[tuple[int, float, float]],
    group: str | None = "home team",
) -> dict[str, Any]:
    return {
        "frame": frame,
        "timestamp": "00:00:00.00",
        "period": period,
        "ball_data": {"x": 0.0, "y": 0.0, "z": 0.0, "is_detected": True},
        "possession": {"player_id": None, "group": group},
        "player_data": [
            {"x": x, "y": y, "player_id": p, "is_detected": True} for p, x, y in players
        ],
    }


def test_match_and_appearances() -> None:
    m = to_match(META)
    assert (m.match_id, m.home_team_id, m.away_team_id) == (
        "skillcorner:7",
        "skillcorner:1",
        "skillcorner:2",
    )
    assert (m.home_score, m.away_score, m.competition_id) == (2, 1, "skillcorner:61")
    apps = {a.player_id: a for a in to_appearances(META)}
    assert set(apps) == {
        "skillcorner:11",
        "skillcorner:12",
        "skillcorner:13",
        "skillcorner:21",
        "skillcorner:23",
    }
    assert (apps["skillcorner:23"].minute_in, apps["skillcorner:23"].minute_out) == (30, 45)
    assert (apps["skillcorner:12"].minute_in, apps["skillcorner:12"].minute_out) == (0, 60)
    assert (
        apps["skillcorner:13"].minute_in,
        apps["skillcorner:13"].minute_out,
        apps["skillcorner:13"].is_starter,
    ) == (60, 90, False)
    assert [apps[f"skillcorner:{p}"].position for p in (11, 12, 13, 21)] == ["GK", "FW", "MD", "DF"]


def test_tracking_home_attacks_left_to_right_in_both_periods_and_sampling() -> None:
    frames = [
        _frame(10, 1, [(11, -45.0, 0.0), (21, 40.0, -20.0)]),  # 1. yarı ev sahibi soldan sağa
        _frame(15, 1, [(11, -45.0, 0.0)]),  # 1 fps'te atlanır
        _frame(30000, 2, [(11, 45.0, 0.0), (21, -40.0, 20.0)], group="away team"),  # 2. yarı ters
        _frame(30010, 2, [(11, 45.0, 0.0)], group=None),
        {"frame": 5, "period": None, "player_data": [], "ball_data": {}, "possession": {}},
    ]
    md = convert_match(META, frames, fps=1)
    assert Capability.TRACKING in md.capabilities and Capability.LINEUPS in md.capabilities
    gk = [t for t in md.tracking if t.player_id == "skillcorner:11"]
    assert [(t.period_id, t.time_seconds) for t in gk] == [(1, 0.0), (2, 0.0), (2, 1.0)]
    # 100 × 60 saha → 105 × 68; ev sahibi kalecisi iki yarıda da solda
    assert all(t.x == pytest.approx(5 * 1.05) for t in gk)
    cb = [t for t in md.tracking if t.player_id == "skillcorner:21"]
    assert [(round(t.x, 2), round(t.y, 2)) for t in cb] == [(94.5, 11.33), (94.5, 11.33)]
    poss = {(t.period_id, t.time_seconds): t.possession_team_id for t in gk}
    assert poss == {(1, 0.0): "skillcorner:1", (2, 0.0): "skillcorner:2", (2, 1.0): None}
    ball = [t for t in md.tracking if t.is_ball]
    assert len(ball) == 3 and ball[0].x == pytest.approx(52.5)


def test_off_pitch_coordinates_are_clipped() -> None:
    md = convert_match(META, [_frame(10, 1, [(12, 52.0, 31.0)])], fps=1)
    (cf,) = [t for t in md.tracking if t.player_id == "skillcorner:12"]
    assert (cf.x, cf.y) == (105.0, 68.0)


def test_lfs_pointer() -> None:
    text = "version https://git-lfs.github.com/spec/v1\noid sha256:abc123\nsize 42\n"
    assert parse_lfs_pointer(text) == ("abc123", 42)
