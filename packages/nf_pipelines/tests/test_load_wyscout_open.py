from nf_pipelines.load_wyscout_open import dataset_record


def test_dataset_record_tags_part_with_open_license() -> None:
    rec = dataset_record("wyscout:364__wyscout:181150", "wyscout:364", "wyscout:181150")
    assert rec.dataset_id == "wyscout_open:wyscout:364__wyscout:181150"
    assert rec.source == "wyscout_open"
    assert rec.competition_id == "wyscout:364"
    assert rec.season_id == "wyscout:181150"
    assert rec.license_id == "CC-BY-4.0"
