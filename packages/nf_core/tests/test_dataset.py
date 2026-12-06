import pytest
from pydantic import ValidationError

from nf_core import DataLicense, DatasetRecord, combine_licenses

OPEN = DataLicense(
    license_id="CC-BY-4.0",
    name="Creative Commons Attribution 4.0",
    url="https://creativecommons.org/licenses/by/4.0/",
    commercial_use=True,
    redistribution=True,
    attribution="Kaynak A",
)
CLOSED = DataLicense(
    license_id="proprietary",
    name="Kulüp sözleşmesi",
    commercial_use=False,
    redistribution=False,
    attribution=None,
    notes="yalnız kulüp içi",
)


def test_dataset_record_roundtrips_license() -> None:
    rec = DatasetRecord.of(
        OPEN, dataset_id="wyscout:c1__s1", source="wyscout_open", competition_id="c1"
    )
    assert rec.license_id == "CC-BY-4.0"
    assert rec.season_id is None
    assert rec.license == OPEN


def test_dataset_record_requires_ids() -> None:
    with pytest.raises(ValidationError):
        DatasetRecord.of(OPEN, dataset_id="", source="x")


def test_combine_most_restrictive_wins() -> None:
    s = combine_licenses([OPEN, CLOSED])
    assert s.commercial_use is False
    assert s.redistribution is False
    assert s.license_ids == ["CC-BY-4.0", "proprietary"]
    assert s.attributions == ["Kaynak A"]


def test_combine_dedupes_and_sorts() -> None:
    other = OPEN.model_copy(update={"attribution": "Kaynak B"})
    s = combine_licenses([other, OPEN, OPEN])
    assert s.commercial_use is True
    assert s.license_ids == ["CC-BY-4.0"]
    assert s.attributions == ["Kaynak A", "Kaynak B"]


def test_combine_empty_grants_nothing() -> None:
    s = combine_licenses([])
    assert s.commercial_use is False
    assert s.redistribution is False
    assert s.license_ids == []
