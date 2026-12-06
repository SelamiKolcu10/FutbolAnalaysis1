"""SourceService: sonuç katmanındaki `sources` koleksiyonu + miras alınan birleşik kısıtlar."""

from pathlib import Path

from nf_core import DataLicense, DatasetRecord
from nf_services import SourceService
from nf_storage.results import ResultParquetStore

OPEN = DataLicense(
    license_id="CC-BY-4.0", name="CC BY", commercial_use=True, redistribution=True, attribution="A"
)
CLOSED = DataLicense(license_id="unknown", name="yok", commercial_use=False, redistribution=False)


def test_sources_summary_inherits_most_restrictive(tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    store.write(
        "sources",
        [
            DatasetRecord.of(OPEN, dataset_id="w:1", source="w").model_dump(mode="json"),
            DatasetRecord.of(CLOSED, dataset_id="u:2", source="unknown").model_dump(mode="json"),
        ],
    )
    out = SourceService(store).sources()
    assert [d.dataset_id for d in out.datasets] == ["w:1", "u:2"]
    assert out.summary.commercial_use is False
    assert out.summary.attributions == ["A"]


def test_sources_empty_grants_nothing(tmp_path: Path) -> None:
    out = SourceService(ResultParquetStore(tmp_path, tenant_id="club_a")).sources()
    assert out.datasets == []
    assert out.summary.commercial_use is False
