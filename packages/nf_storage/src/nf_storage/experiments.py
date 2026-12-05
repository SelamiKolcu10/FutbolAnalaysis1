"""Deney kaydı: her doğrulama/deney çalışması tek JSON satırı olarak eklenir (yalnızca ekleme).

Yerleşim: `<root>/<tenant_id>/runs.jsonl`. MLflow yerine hafif bir kayıt (yeni bağımlılık yok);
"bu parametre Hit@10'u artırdı mı?" sorusu kayıttan cevaplanır.
"""

import json
import re
import uuid
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_NAME_RE = re.compile(r"^[A-Za-z0-9_-]+$")


class ExperimentLog:
    def __init__(self, root: Path, tenant_id: str) -> None:
        if not _NAME_RE.match(tenant_id):
            raise ValueError(f"geçersiz kiracı kimliği: {tenant_id!r}")
        self.path = root / tenant_id / "runs.jsonl"

    def log(
        self,
        experiment: str,
        *,
        params: Mapping[str, Any],
        metrics: Mapping[str, Any],
        data_version: str | None = None,
        versions: Mapping[str, str] | None = None,
    ) -> str:
        """Çalışmayı ekler ve kimliğini döndürür. Değerler JSON uyumlu olmalı."""
        run_id = uuid.uuid4().hex
        record = {
            "run_id": run_id,
            "logged_at": datetime.now(UTC).isoformat(),
            "experiment": experiment,
            "data_version": data_version,
            "versions": dict(versions or {}),
            "params": dict(params),
            "metrics": dict(metrics),
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        return run_id

    def runs(self, experiment: str | None = None) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
        return [r for r in rows if experiment is None or r["experiment"] == experiment]
