from pathlib import Path

from nf_pipelines.build_match_reports import main
from nf_storage.canonical import CanonicalParquetStore
from nf_storage.results import ResultParquetStore

from .test_match_report_pipeline import _match


def test_writes_only_match_reports_with_windows(tmp_path: Path) -> None:
    from nf_core import Competition

    store = CanonicalParquetStore(tmp_path / "c", tenant_id="public")
    store.write_match_data(
        "p", [_match(f"m{i}", i, n) for i, n in enumerate((8, 9, 10, 11, 12, 40), 1)]
    )
    store.write("competitions", "p", [Competition(competition_id="c", name="Lig")])
    results = tmp_path / "r"
    assert main(["--canonical", str(tmp_path / "c"), "--results", str(results)]) == 0
    assert sorted(p.stem for p in (results / "public").glob("*.parquet")) == ["match_reports"]
    rows = ResultParquetStore(results, tenant_id="public").read("match_reports")
    assert len(rows) == 12 and len(rows[0]["windows"]) == 7
