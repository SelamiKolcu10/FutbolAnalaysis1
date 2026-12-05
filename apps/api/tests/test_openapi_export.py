"""Depodaki `openapi.json` API ile aynı olmalı; değilse TS tipleri eskimiştir."""

from pathlib import Path

from nf_api.openapi_export import DEFAULT_TARGET, render

ROOT = Path(__file__).resolve().parents[3]


def test_committed_schema_is_current() -> None:
    committed = (ROOT / DEFAULT_TARGET).read_text(encoding="utf-8")
    assert committed == render(), (
        "OpenAPI şeması eski: `uv run python -m nf_api.openapi_export` ve `pnpm gen:api` çalıştırın"
    )
