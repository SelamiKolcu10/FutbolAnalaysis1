"""Erişim anahtarıyla kimlik doğrulama (Faz 5j). G/Ç yapmaz; anahtar deposu
(`nf_storage.protocols.ApiKeyStore`) dışarıdan verilir.

Anahtar `nf_` + 256 bit rastgele; yalnızca SHA-256 özeti saklanır (yüksek entropi → yavaş özet
gerekmez). Kiracı anahtardan çıkar, istemci kiracı seçemez. İptal = kaydı silmek, anında etkili.
"""

import hashlib
import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel

from nf_storage.protocols import ApiKeyStore

KEY_PREFIX = "nf_"
_MAX_KEY_LEN = 128  # üretilen anahtar 46 karakter; daha uzunu özetlenmeden reddedilir


class SessionOut(BaseModel):
    tenant_id: str
    label: str


@dataclass(frozen=True)
class IssuedKey:
    api_key: str = field(repr=False)  # yalnızca bir kez gösterilir; log'a çıkmaz
    record: dict[str, str]


def hash_api_key(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class AuthService:
    def __init__(self, keys: ApiKeyStore) -> None:
        self.keys = keys

    def issue(self, tenant_id: str, label: str, now: datetime | None = None) -> IssuedKey:
        """Yeni anahtar üretir ve özetini kaydeder; ham anahtar yalnızca dönüşte vardır."""
        if not label.strip():
            raise ValueError("anahtar etiketi boş olamaz (ör. kulüp ve kişi adı)")
        raw = KEY_PREFIX + secrets.token_urlsafe(32)
        digest = hash_api_key(raw)
        record = {
            "key_id": digest[:12],
            "key_hash": digest,
            "tenant_id": tenant_id,
            "label": label.strip(),
            "created_at": (now or datetime.now(UTC)).isoformat(timespec="seconds"),
        }
        self.keys.add(record)  # kiracı adı depoda doğrulanır
        return IssuedKey(api_key=raw, record=record)

    def authenticate(self, raw: str | None) -> SessionOut | None:
        if not raw or not raw.startswith(KEY_PREFIX) or len(raw) > _MAX_KEY_LEN:
            return None
        found = self.keys.find(hash_api_key(raw))
        if found is None:
            return None
        return SessionOut(tenant_id=found["tenant_id"], label=found["label"])

    def list(self) -> list[dict[str, Any]]:
        """Kayıtlar, özet olmadan (listeleme ve iptal için `key_id` yeter)."""
        return [{k: v for k, v in r.items() if k != "key_hash"} for r in self.keys.list()]

    def revoke(self, key_id: str) -> int:
        return self.keys.remove(key_id)
