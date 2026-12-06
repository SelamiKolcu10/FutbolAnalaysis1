import json
from pathlib import Path

from nf_core import Capability
from nf_pipelines.load_skillcorner_open import dataset_record, load
from nf_storage.canonical import CanonicalParquetStore


def _meta(match_id: int) -> dict[str, object]:
    def player(pid: int, team: int) -> dict[str, object]:
        return {
            "id": pid,
            "team_id": team,
            "first_name": "Ad",
            "last_name": str(pid),
            "short_name": f"A. {pid}",
            "start_time": "00:00:00",
            "player_role": {"position_group": "Midfield", "acronym": "CM"},
            "playing_time": {
                "sequences": [{"period": "period_1", "start_frame": 10, "end_frame": 610}]
            },
        }

    return {
        "id": match_id,
        "date_time": "2024-11-23T06:00:00Z",
        "home_team": {"id": 1, "short_name": "Ev"},
        "away_team": {"id": 2, "short_name": "Konuk"},
        "home_team_score": 1,
        "away_team_score": 0,
        "pitch_length": 105,
        "pitch_width": 68,
        "home_team_side": ["left_to_right", "right_to_left"],
        "competition_edition": {
            "competition": {"id": 61, "name": "A-League", "area": "AUS"},
            "season": {"id": 95, "name": "2024/2025"},
        },
        "match_periods": [{"period": 1, "start_frame": 10, "end_frame": 610}],
        "players": [player(11, 1), player(21, 2)],
    }


def _write_raw(root: Path, match_ids: list[int]) -> None:
    root.mkdir(parents=True)
    (root / "matches.json").write_text(json.dumps([{"id": m} for m in match_ids]), encoding="utf-8")
    for m in match_ids:
        folder = root / "matches" / str(m)
        folder.mkdir(parents=True)
        (folder / f"{m}_match.json").write_text(json.dumps(_meta(m)), encoding="utf-8")
        frames = [
            {
                "frame": f,
                "period": 1,
                "ball_data": {"x": 0.0, "y": 0.0, "is_detected": True},
                "possession": {"group": "home team"},
                "player_data": [
                    {"x": -10.0, "y": 0.0, "player_id": 11, "is_detected": True},
                    {"x": 10.0, "y": 0.0, "player_id": 21, "is_detected": False},
                ],
            }
            for f in range(10, 60)
        ]
        lines = "\n".join(json.dumps(x) for x in frames)
        (folder / f"{m}_tracking_extrapolated.jsonl").write_text(lines, encoding="utf-8")


def test_load_writes_per_match_parts_and_shared_tables(tmp_path: Path) -> None:
    raw, out = tmp_path / "raw", tmp_path / "canonical"
    _write_raw(raw, [7, 8])
    summary = load(raw, out)
    assert (summary.matches, summary.failures) == (2, [])
    assert summary.tracking_rows == 2 * 5 * 3  # 50 kare / 10 → 5 örnek × (top + 2 oyuncu)
    store = CanonicalParquetStore(out, tenant_id="skillcorner_open")
    md = store.read_match_data("skillcorner:8")
    assert Capability.TRACKING in md.capabilities
    assert len(store.read("teams")) == 2 and len(store.read("players")) == 2
    (rec,) = store.read("datasets")
    assert rec == dataset_record(
        "skillcorner:61__skillcorner:95", "skillcorner:61", "skillcorner:95"
    )
    assert len(store.read_all_match_data()) == 2


def test_dataset_record_is_mit_with_attribution() -> None:
    rec = dataset_record("p", "c", "s")
    assert rec.license.commercial_use and rec.license.redistribution
    assert "SkillCorner" in (rec.license.attribution or "")
