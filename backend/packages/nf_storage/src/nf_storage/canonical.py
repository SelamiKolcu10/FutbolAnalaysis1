"""Kanonik katman deposu: kiracı başına klasör, tablo başına Parquet dosyaları, DuckDB görünümleri.

Yerleşim: `<root>/<tenant_id>/<tablo>/<parça>.parquet`. Aynı parçayı yeniden yazmak o parçanın
dosyasını yeniler (yeniden üretilebilir katman). Başka kiracının klasörüne erişim yolu yoktur.
"""

import re
from collections.abc import Sequence
from datetime import datetime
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
    DatasetRecord,
    FreezeFramePlayer,
    MarketValue,
    Match,
    MatchData,
    Player,
    Season,
    Team,
    TrackingPoint,
    Transfer,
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
    "freeze_frames": FreezeFramePlayer,
    "tracking": TrackingPoint,
    "transfers": Transfer,
    "market_values": MarketValue,
    "datasets": DatasetRecord,
}

_TENANT_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9_.-]")


class StorageError(Exception):
    pass


def _assemble(
    match: Match,
    appearances: list[Appearance],
    actions: list[Action],
    frames: list[FreezeFramePlayer] | None = None,
    tracking: list[TrackingPoint] | None = None,
) -> MatchData:
    """Okunan satırlardan MatchData. Yetenekler saklanmaz; içerikten türetilir."""
    frames = frames or []
    caps = {Capability.EVENTS} if actions else set()
    if appearances:
        caps.add(Capability.LINEUPS)
    if frames:
        caps.add(Capability.FREEZE_FRAMES)
    tracking = tracking or []
    if tracking:
        caps.add(Capability.TRACKING)
    return MatchData(
        match=match,
        capabilities=frozenset(caps),
        appearances=tuple(appearances),
        actions=tuple(sorted(actions, key=lambda a: a.action_id)),
        freeze_frames=tuple(sorted(frames, key=lambda f: f.action_id)),
        tracking=tuple(tracking),
    )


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
        self.write("freeze_frames", part, [f for md in items for f in md.freeze_frames])
        self.write("tracking", part, [t for md in items for t in md.tracking])

    def _read[M: BaseModel](
        self,
        table: str,
        model: type[M],
        where: tuple[str, Any] | None,
        *,
        match_ids: set[str] | None = None,
    ) -> list[M]:
        """`where`: eşitlik; `match_ids`: küme süzgeci. İkisi de Arrow okumasında uygulanır
        (diğer liglerin satırları nesneye çevrilmez — bellek)."""
        files = self._files(table)
        if not files or (match_ids is not None and not match_ids):
            return []
        dataset = ds.dataset([str(f) for f in files], schema=arrow_schema(model), format="parquet")
        expr = pc.field(where[0]) == where[1] if where else None
        if match_ids is not None:
            in_ids = pc.field("match_id").isin(sorted(match_ids))
            expr = in_ids if expr is None else expr & in_ids
        return from_table(dataset.to_table(filter=expr), model)

    def read(self, table: str, *, where: tuple[str, Any] | None = None) -> list[CanonicalModel]:
        """Tablonun kayıtları; `where=(sütun, değer)` eşitlik filtresi."""
        return list(self._read(table, self._model(table), where))

    def read_match_data(self, match_id: str, *, with_tracking: bool = True) -> MatchData:
        key = ("match_id", match_id)
        matches = self._read("matches", Match, key)
        if not matches:
            raise StorageError(f"maç bulunamadı: {match_id} (kiracı {self.tenant_id})")
        appearances = self._read("appearances", Appearance, key)
        actions = self._read("actions", Action, key)
        frames = self._read("freeze_frames", FreezeFramePlayer, key)
        tracking = self._read("tracking", TrackingPoint, key) if with_tracking else []
        return _assemble(matches[0], appearances, actions, frames, tracking)

    def read_all_match_data(
        self,
        competition_id: str | None = None,
        *,
        before: datetime | None = None,
        with_tracking: bool = False,
    ) -> list[MatchData]:
        """Tüm maçlar (isteğe bağlı yarışma filtresi), tabloları bir kez okuyarak.

        Lig ölçeğinde graf kurmak için; maç maç `read_match_data` çağırmaktan çok daha hızlı.
        `before`: backtest kesmesi. Yalnızca başlama saati kesmeden önce olan maçlar okunur;
        başlama saati bilinmeyen maç, sızıntı olmadığı kanıtlanamadığı için dışarıda kalır.
        `with_tracking`: takip verisi maç başına ~10⁵ satırdır; toplu okumada yalnız istenirse.
        """
        where = ("competition_id", competition_id) if competition_id else None
        matches = self._read("matches", Match, where)
        if before is not None:
            matches = [m for m in matches if m.kickoff is not None and m.kickoff < before]
        ids = {m.match_id for m in matches}
        apps: dict[str, list[Appearance]] = {}
        for a in self._read("appearances", Appearance, None, match_ids=ids):
            apps.setdefault(a.match_id, []).append(a)
        acts: dict[str, list[Action]] = {}
        for x in self._read("actions", Action, None, match_ids=ids):
            acts.setdefault(x.match_id, []).append(x)
        frames: dict[str, list[FreezeFramePlayer]] = {}
        for f in self._read("freeze_frames", FreezeFramePlayer, None, match_ids=ids):
            frames.setdefault(f.match_id, []).append(f)
        tracks: dict[str, list[TrackingPoint]] = {}
        if with_tracking:
            for t in self._read("tracking", TrackingPoint, None, match_ids=ids):
                tracks.setdefault(t.match_id, []).append(t)
        return [
            _assemble(
                m,
                apps.get(m.match_id, []),
                acts.get(m.match_id, []),
                frames.get(m.match_id),
                tracks.get(m.match_id),
            )
            for m in sorted(matches, key=lambda m: (m.kickoff is None, m.kickoff, m.match_id))
        ]

    def connect(self) -> duckdb.DuckDBPyConnection:
        """Bellek içi DuckDB bağlantısı; bu kiracının her dolu tablosu için bir görünüm."""
        con = duckdb.connect()
        for table in TABLES:
            if self._files(table):
                pattern = (self.base / table / "*.parquet").as_posix()
                con.execute(f"CREATE VIEW {table} AS SELECT * FROM read_parquet('{pattern}')")
        return con
