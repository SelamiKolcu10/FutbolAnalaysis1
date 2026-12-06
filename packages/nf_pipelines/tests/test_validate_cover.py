from datetime import UTC, datetime
from pathlib import Path

from nf_core import Action, Appearance, Capability, FreezeFramePlayer, Match, MatchData
from nf_pipelines.validate_cover import evaluate, main, markdown
from nf_storage.canonical import CanonicalParquetStore


def _match(mid: str, day: int, covered: bool) -> MatchData:
    action = Action(
        action_id=0,
        match_id=mid,
        period_id=1,
        time_seconds=1.0,
        team_id="t1",
        player_id="a",
        action_type="tackle",
        result="success",
        bodypart="foot",
        start_x=40.0,
        start_y=34.0,
        end_x=40.0,
        end_y=34.0,
    )
    rows = [(True, 40.0, 34.0), (False, 45.0, 34.0)]
    rows.append((False, 31.0, 34.0) if covered else (False, 70.0, 10.0))
    frames = tuple(
        FreezeFramePlayer(
            match_id=mid, action_id=0, teammate=True, actor=actor, keeper=False, x=x, y=y
        )
        for actor, x, y in rows
    )
    return MatchData(
        match=Match(
            match_id=mid,
            competition_id="c",
            season_id="s",
            home_team_id="t1",
            away_team_id=f"o{day}",
            kickoff=datetime(2024, 1, day, tzinfo=UTC),
        ),
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS, Capability.FREEZE_FRAMES}),
        appearances=(
            Appearance(
                match_id=mid,
                team_id="t1",
                player_id="a",
                is_starter=True,
                minute_in=0,
                minute_out=90,
            ),
        ),
        actions=(action,),
        freeze_frames=frames,
    )


def test_evaluate_focus_team_and_rates() -> None:
    r = evaluate([_match("m1", 1, True), _match("m2", 2, False), _match("m3", 3, True)])
    assert r["focus_team"] == "t1"
    assert r["all"]["engagements"] == 3
    assert r["focus"]["cover_rate"] == 2 / 3
    assert r["focus_players"][0]["player_id"] == "a"
    assert r["reliability"]["verdict"] == "inconclusive"
    assert "inconclusive" in markdown(r)


def test_main_writes_outputs(tmp_path: Path) -> None:
    store = CanonicalParquetStore(tmp_path / "c", tenant_id="statsbomb_open")
    store.write_match_data("p", [_match("m1", 1, True)])
    code = main(
        [
            "--canonical",
            str(tmp_path / "c"),
            "--experiments",
            str(tmp_path / "e"),
            "--out",
            str(tmp_path / "o"),
        ]
    )
    assert code == 0
    assert (tmp_path / "o" / "cover.json").exists()
