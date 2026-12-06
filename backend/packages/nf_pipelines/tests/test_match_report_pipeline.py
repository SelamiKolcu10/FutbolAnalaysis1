from datetime import UTC, datetime
from pathlib import Path

from nf_core import Action, Appearance, Capability, Match, MatchData
from nf_pipelines.match_report import main
from nf_storage.canonical import CanonicalParquetStore


def _match(mid: str, day: int, passes: int) -> MatchData:
    actions = tuple(
        Action(
            action_id=i,
            match_id=mid,
            period_id=1,
            time_seconds=float(i),
            team_id="t1" if i < passes else "t2",
            player_id=("p1", "p2")[i % 2] if i < passes else "q1",
            action_type="pass",
            result="success",
            bodypart="foot",
            start_x=40.0,
            start_y=30.0,
            end_x=50.0,
            end_y=30.0,
            possession_id=0 if i < passes else 1,
            xt=0.01,
        )
        for i in range(passes + 3)
    )
    apps = tuple(
        Appearance(
            match_id=mid, team_id=t, player_id=p, is_starter=True, minute_in=0, minute_out=90
        )
        for p, t in (("p1", "t1"), ("p2", "t1"), ("q1", "t2"))
    )
    return MatchData(
        match=Match(
            match_id=mid,
            competition_id="c",
            season_id="s",
            home_team_id="t1",
            away_team_id="t2",
            kickoff=datetime(2024, 1, day, tzinfo=UTC),
            home_score=1,
            away_score=0,
        ),
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=apps,
        actions=actions,
    )


def test_main_writes_report_for_match_and_last_team_matches(tmp_path: Path) -> None:
    store = CanonicalParquetStore(tmp_path / "c", tenant_id="public")
    store.write_match_data(
        "p", [_match(f"m{i}", i, n) for i, n in enumerate((8, 9, 10, 11, 12, 40), 1)]
    )
    out = tmp_path / "o"
    assert main(["--canonical", str(tmp_path / "c"), "--out", str(out), "--match", "m6"]) == 0
    text = (out / "m6.md").read_text(encoding="utf-8")
    assert "Başarılı pas | 40 | 10" in text and "**dikkat**" in text
    assert (
        main(["--canonical", str(tmp_path / "c"), "--out", str(out), "--team", "t1", "--last", "2"])
        == 0
    )
    assert (out / "m5.md").exists()
    assert main(["--canonical", str(tmp_path / "c"), "--out", str(out), "--team", "t9"]) == 1
