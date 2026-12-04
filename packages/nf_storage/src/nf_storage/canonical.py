"""Kanonik katman deposu: kiracı başına klasör, tablo başına Parquet dosyaları, DuckDB görünümleri.

Yerleşim: `<root>/<tenant_id>/<tablo>/<parça>.parquet`. Aynı parçayı yeniden yazmak o parçanın
dosyasını yeniler (yeniden üretilebilir katman). Başka kiracının klasörüne erişim yolu yoktur.
"""

import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import duckdb
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq
from pydantic import BaseModel

from nf_core import (
    Action,
    Appearance,
    CanonicalModel,
    Capability,
    Competition,
    Match,
    MatchData,
    Player,
    Season,
    Team,
)
from nf_storage.arrow_schema import arrow_schema, from_table, to_table

TABLES: dict[str, type[CanonicalModel]] = {
    "competitions": Competition,
    "seasons": Season,
    "teams": Team,
    "players": Player,
    "matches": Match,
    "appearances": Appearance,
    "actions": Action,
}

_TENANT_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9_.-]")


class StorageError(Exception):
    pass


def _safe_part(part: str) -> str:
    """Parça adını dosya adına çevirir (Windows'ta `:` ve `/` geçersiz)."""
    return _UNSAFE_CHARS.sub("_", part)


class CanonicalParquetStore:
    def __init__(self, root: Path, tenant_id: str) -> None:
        if not _TENANT_RE.match(tenant_id):
            raise StorageError(f"geçersiz kiracı kimliği: {tenant_id!r}")
        self.tenant_id = tenant_id
        self.base = Path(root) / tenant_id

    def _model(self, table: str) -> type[CanonicalModel]:
        try:
            return TABLES[table]
        except KeyError:
            raise StorageError(f"bilinmeyen tablo: {table!r}. Tablolar: {sorted(TABLES)}") from None

    def _files(self, table: str) -> list[Path]:
        return sorted((self.base / table).glob("*.parquet"))

    def write(self, table: str, part: str, records: Sequence[CanonicalModel]) -> Path:
        model = self._model(table)
        folder = self.base / table
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{_safe_part(part)}.parquet"
        pq.write_table(to_table(list(records), model), path)
        return path

    def write_match_data(self, part: str, items: Sequence[MatchData]) -> None:
        self.write("matches", part, [md.match for md in items])
        self.write("appearances", part, [a for md in items for a in md.appearances])
        self.write("actions", part, [a for md in items for a in md.actions])

    def _read[M: BaseModel](
        self, table: str, model: type[M], where: tuple[str, Any] | None
    ) -> list[M]:
        files = self._files(table)
        if not files:
            return []
        dataset = ds.dataset([str(f) for f in files], schema=arrow_schema(model), format="parquet")
        expr = pc.field(where[0]) == where[1] if where else None
        return from_table(dataset.to_table(filter=expr), model)

    def read(self, table: str, *, where: tuple[str, Any] | None = None) -> list[CanonicalModel]:
        """Tablonun kayıtları; `where=(sütun, değer)` eşitlik filtresi."""
        return list(self._read(table, self._model(table), where))

    def read_match_data(self, match_id: str) -> MatchData:
        key = ("match_id", match_id)
        matches = self._read("matches", Match, key)
        if not matches:
            raise StorageError(f"maç bulunamadı: {match_id} (kiracı {self.tenant_id})")
        appearances = self._read("appearances", Appearance, key)
        actions = sorted(self._read("actions", Action, key), key=lambda a: a.action_id)
        # Yetenekler saklanmaz; içerikten türetilir.
        caps = {Capability.EVENTS} if actions else set()
        if appearances:
            caps.add(Capability.LINEUPS)
        return MatchData(
            match=matches[0],
            capabilities=frozenset(caps),
            appearances=tuple(appearances),
            actions=tuple(actions),
        )

    def connect(self) -> duckdb.DuckDBPyConnection:
        """Bellek içi DuckDB bağlantısı; bu kiracının her dolu tablosu için bir görünüm."""
        con = duckdb.connect()
        for table in TABLES:
            if self._files(table):
                pattern = (self.base / table / "*.parquet").as_posix()
                con.execute(f"CREATE VIEW {table} AS SELECT * FROM read_parquet('{pattern}')")
        return con
