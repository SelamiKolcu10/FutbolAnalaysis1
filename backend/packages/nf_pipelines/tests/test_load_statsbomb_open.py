from nf_pipelines.load_statsbomb_open import dataset_record, frame_coverage


def test_dataset_record_carries_cautious_statsbomb_license() -> None:
    rec = dataset_record("statsbomb:9__statsbomb:281", "statsbomb:9", "statsbomb:281")
    assert rec.dataset_id == "statsbomb_open:statsbomb:9__statsbomb:281"
    assert rec.source == "statsbomb_open"
    assert (rec.competition_id, rec.season_id) == ("statsbomb:9", "statsbomb:281")
    assert not rec.commercial_use and not rec.redistribution


def test_frame_coverage_detects_mismatched_versions() -> None:
    events = [{"id": "a"}, {"id": "b"}]
    assert frame_coverage(events, []) == 1.0
    assert frame_coverage(events, [{"event_uuid": "a"}, {"event_uuid": "b"}]) == 1.0
    assert frame_coverage(events, [{"event_uuid": "a"}, {"event_uuid": "x"}]) == 0.5
