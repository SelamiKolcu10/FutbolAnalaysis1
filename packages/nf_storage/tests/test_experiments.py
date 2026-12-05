import json
from pathlib import Path

import pytest

from nf_storage.experiments import ExperimentLog


def test_log_appends_runs_with_id_and_time(tmp_path: Path) -> None:
    log = ExperimentLog(tmp_path, tenant_id="public")
    first = log.log("self_retrieval", params={"k": 10}, metrics={"mrr": 0.5}, data_version="d1")
    second = log.log("self_retrieval", params={"k": 5}, metrics={"mrr": 0.4}, data_version="d1")
    assert first != second
    runs = log.runs()
    assert [r["run_id"] for r in runs] == [first, second]
    assert runs[0]["experiment"] == "self_retrieval"
    assert runs[0]["params"] == {"k": 10}
    assert runs[0]["metrics"] == {"mrr": 0.5}
    assert runs[0]["data_version"] == "d1"
    assert "logged_at" in runs[0]
    lines = (tmp_path / "public" / "runs.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2 and json.loads(lines[1])["run_id"] == second


def test_runs_filter_by_experiment_and_empty_log(tmp_path: Path) -> None:
    log = ExperimentLog(tmp_path, tenant_id="public")
    assert log.runs() == []
    log.log("a", params={}, metrics={"x": 1.0})
    log.log("b", params={}, metrics={"x": 2.0}, versions={"similarity": "1.0.0"})
    assert [r["metrics"]["x"] for r in log.runs("b")] == [2.0]
    assert log.runs("b")[0]["versions"] == {"similarity": "1.0.0"}


def test_invalid_tenant_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="kiracı"):
        ExperimentLog(tmp_path, tenant_id="../x")
