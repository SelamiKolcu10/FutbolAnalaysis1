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


class ApiKeyStore(Protocol):
    """Erişim anahtarı kayıtları. Kiracısızdır: istek gelince kiracı henüz bilinmez, kayıt anahtarın
    özetiyle (`key_hash`) bulunur. Ham anahtar hiçbir zaman saklanmaz. Kayıt alanları:
    `key_id` (listeleme/iptal), `key_hash`, `tenant_id`, `label`, `created_at`."""

    def add(self, record: Mapping[str, Any]) -> None: ...

    def find(self, key_hash: str) -> dict[str, Any] | None: ...

    def list(self) -> list[dict[str, Any]]: ...

    def remove(self, key_id: str) -> int: ...
