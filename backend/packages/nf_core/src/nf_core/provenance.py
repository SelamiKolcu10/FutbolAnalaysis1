"""Her sonucun kökeni: veri versiyonu + algoritma versiyonu + parametreler."""

import hashlib
import json

from pydantic import Field, JsonValue

from nf_core.models.base import CanonicalModel


class Provenance(CanonicalModel):
    data_version: str
    algorithm: str
    algorithm_version: str
    params: dict[str, JsonValue] = Field(default_factory=dict)

    def cache_key(self) -> str:
        """Alan ve parametre sırasından bağımsız, kararlı sha256 anahtarı."""
        payload = json.dumps(
            self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
