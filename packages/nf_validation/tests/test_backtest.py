from datetime import UTC, datetime
from typing import Any

from nf_validation.backtest import ReplacementEvent, future, history, replacement_events

BASE = [("a", 0, 90, "DF"), ("h", 0, 90, "MD"), ("b", 0, 90, "FW")]
OPP = [("q", 0, 90, "MD"), ("r", 0, 90, "MD")]


def _m(make: Any, i: int, lineup: list[tuple[str, int, int, str]]) -> Any:
    chains = {"t1": [[p for p, *_ in lineup]], "t2": [["q", "r"]]}
    return make(f"m{i}", i, "t1", "t2", {"t1": lineup, "t2": OPP}, chains)


def test_history_and_future_split_on_kickoff(lineup_match: Any) -> None:
    ms = [_m(lineup_match, i, BASE) for i in range(4)]
    cut = datetime(2017, 8, 3, tzinfo=UTC)  # m2'nin başlama anı
    assert [m.match.match_id for m in history(ms, cut)] == ["m0", "m1"]
    assert [m.match.match_id for m in future(ms, cut)] == ["m2", "m3"]


def test_single_new_starter_is_the_replacement(lineup_match: Any) -> None:
    ms = [
        _m(lineup_match, 0, BASE),
        _m(lineup_match, 1, [("a", 0, 90, "DF"), ("e", 0, 90, "MD"), ("b", 0, 90, "FW")]),
        _m(lineup_match, 2, BASE),
    ]
    events, ambiguous = replacement_events(ms, "t1", "h", present_min_minutes=60)
    assert ambiguous == 0
    assert events == [
        ReplacementEvent(
            team_id="t1",
            player_id="h",
            match_id="m1",
            kickoff=ms[1].match.kickoff,
            replacement_id="e",
            previous_starters=("a", "b", "h"),
        )
    ]


def test_several_new_starters_resolved_by_position_else_ambiguous(lineup_match: Any) -> None:
    by_position = [("a", 0, 90, "DF"), ("e", 0, 90, "MD"), ("f", 0, 90, "FW")]
    unresolved = [("a", 0, 90, "DF"), ("e", 0, 90, "FW"), ("f", 0, 90, "FW")]
    ms = [
        _m(lineup_match, 0, BASE),
        _m(lineup_match, 1, by_position),  # b de yok; h'nin mevkisi MD → e
        _m(lineup_match, 2, unresolved),  # MD yeni oyuncu yok → belirsiz
        _m(lineup_match, 3, BASE),
    ]
    events, ambiguous = replacement_events(ms, "t1", "h", present_min_minutes=60)
    assert [(e.match_id, e.replacement_id) for e in events] == [("m1", "e")]
    assert ambiguous == 1
