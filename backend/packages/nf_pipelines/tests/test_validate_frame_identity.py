from datetime import UTC, datetime
from pathlib import Path

from nf_core import Action, Appearance, Capability, FreezeFramePlayer, Match, MatchData
from nf_pipelines.validate_frame_identity import evaluate, main, markdown
from nf_storage.canonical import CanonicalParquetStore

H, A = "t1", "t2"
SPOTS = {"a": (20.0, 10.0), "b": (60.0, 30.0), "e": (80.0, 55.0)}


def _match(mid: str, day: int) -> MatchData:
    match = Match(
        match_id=mid,
        competition_id="c",
        season_id="s",
        home_team_id=H,
        away_team_id=A,
        kickoff=datetime(2024, 1, day, tzinfo=UTC),
    )
    apps = tuple(
        Appearance(
            match_id=mid,
            team_id=team,
            player_id=f"{mid}{pid}" if team == A else pid,
            is_starter=True,
            minute_in=0,
            minute_out=90,
            position="MD",
        )
        for team in (H, A)
        for pid in SPOTS
    )
    actions: list[Action] = []
    frames: list[FreezeFramePlayer] = []
    t = 0.0

    def act(pid: str, xy: tuple[float, float], dt: float = 10.0) -> int:
        nonlocal t
        t += dt
        actions.append(
            Action(
                action_id=len(actions),
                match_id=mid,
                period_id=1,
                time_seconds=t,
                team_id=H,
                player_id=pid,
                action_type="pass",
                result="success",
                bodypart="foot",
                start_x=xy[0],
                start_y=xy[1],
                end_x=xy[0],
                end_y=xy[1],
            )
        )
        return len(actions) - 1

    for _ in range(3):
        for pid, xy in SPOTS.items():
            act(pid, xy)
    for _ in range(4):  # a pas verir, 0,5 sn sonra b alır → b'nin satırı etiketlenir
        aid = act("a", SPOTS["a"])
        for pid, (x, y) in SPOTS.items():
            frames.append(
                FreezeFramePlayer(
                    match_id=mid,
                    action_id=aid,
                    teammate=True,
                    actor=pid == "a",
                    keeper=False,
                    x=x + 0.5,
                    y=y,
                )
            )
        act("b", SPOTS["b"], dt=0.5)
    return MatchData(
        match=match,
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS, Capability.FREEZE_FRAMES}),
        appearances=apps,
        actions=tuple(actions),
        freeze_frames=tuple(frames),
    )


def test_evaluate_splits_by_date_and_applies_rule() -> None:
    matches = [_match("m2", 2), _match("m1", 1), _match("m3", 3), _match("m4", 4)]
    result = evaluate(matches)
    assert result["matches"] == {"dev": ["m1", "m2"], "test": ["m3", "m4"]}
    assert result["variants"]["prior"]["test_primary"]["n"] == 8
    assert result["test_accuracy"] == 1.0
    # havuz 2 (b, e) → taban 0,5; 3 × taban = 1,5 > 1,0 → küçük havuzda kural geçmez
    assert result["test_random_baseline"] == 0.5
    assert result["passed"] is False
    assert "GEÇMEDİ" in markdown(result)
    assert evaluate(matches, baseline_multiple=1.5)["passed"] is True


def test_main_writes_report_and_experiment(tmp_path: Path) -> None:
    store = CanonicalParquetStore(tmp_path / "canonical", tenant_id="statsbomb_open")
    store.write_match_data("p", [_match("m1", 1), _match("m2", 2)])
    out = tmp_path / "out"
    code = main(
        [
            "--canonical",
            str(tmp_path / "canonical"),
            "--experiments",
            str(tmp_path / "exp"),
            "--out",
            str(out),
        ]
    )
    assert code == 0
    assert (out / "frame_identity.json").exists()
    assert (tmp_path / "exp" / "statsbomb_open" / "runs.jsonl").exists()
