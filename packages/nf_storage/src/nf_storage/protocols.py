"""Depo arayüzleri. Ağır bağımlılık (pyarrow, pymongo) import etmez; servis katmanı yalnızca bunu
görür, uygulamayı (Parquet, MongoDB) dışarıdan alır."""

from collections.abc import Mapping, Sequence
from typing import Any, Protocol


class ResultStore(Protocol):
    """Kiracıya bağlı sonuç deposu: `write` koleksiyonu yeniler, `read` yazılış sırasıyla döner;
    `where` alan eşitliği filtresidir."""

    def write(self, collection: str, rows: Sequence[Mapping[str, Any]]) -> object: ...

    def read(
        self, collection: str, where: Mapping[str, Any] | None = None
    ) -> list[dict[str, Any]]: ...
