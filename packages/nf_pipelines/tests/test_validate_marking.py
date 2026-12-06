from pathlib import Path

from nf_core import Appearance, Capability, Match, MatchData, TrackingPoint
from nf_pipelines.validate_marking import evaluate, main, markdown
from nf_storage.canonical import CanonicalParquetStore

LINEUP = {"cb": ("t1", "DF"), "st1": ("t1", "FW"), "ocb": ("t2", "DF"), "st2": ("t2", "FW")}
# t2 topa sahipken t1'in stoperi t2 forvetini, t1 forveti t2 stoperini tutar (ve tersi)
SPOTS = {"cb": (30.0, 34.0), "st2": (32.0, 34.0), "st1": (70.0, 34.0), "ocb": (72.0, 34.0)}


def _md() -> MatchData:
    points = [
        TrackingPoint(
            match_id="m1",
            frame=f,
            period_id=1,
            time_seconds=f / 10,
            player_id=pid,
            team_id=LINEUP[pid][0],
            x=x,
            y=y,
            detected=True,
            possession_team_id="t2" if f < 50 else "t1",
        )
        for f in range(10, 100, 10)
        for pid, (x, y) in SPOTS.items()
    ]
    return MatchData(
        match=Match(
            match_id="m1", competition_id="c", season_id="s", home_team_id="t1", away_team_id="t2"
        ),
        capabilities=frozenset({Capability.LINEUPS, Capability.TRACKING}),
        appearances=tuple(
            Appearance(
                match_id="m1",
                team_id=t,
                player_id=p,
                is_starter=True,
                minute_in=0,
                minute_out=90,
                position=pos,
            )
            for p, (t, pos) in LINEUP.items()
        ),
        tracking=tuple(points),
    )


def test_evaluate_rule_and_persistence() -> None:
    r = evaluate([_md()])
    assert r["matches"] == 1
    assert r["all"]["shares"]["DF"] == {"FW": 1.0}
    assert r["all"]["shares"]["FW"] == {"DF": 1.0}
    assert r["passed"] is True
    assert r["all"]["persistence"] == 1.0
    assert "GEÇTİ" in markdown(r)


def test_main_reads_matches_one_by_one(tmp_path: Path) -> None:
    CanonicalParquetStore(tmp_path / "c", tenant_id="skillcorner_open").write_match_data(
        "p", [_md()]
    )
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
    assert code == 0 and (tmp_path / "o" / "marking.json").exists()
