from pydantic import BaseModel, ConfigDict


class CanonicalModel(BaseModel):
    """Tüm kanonik tiplerin tabanı: değişmez, bilinmeyen alanı reddeder."""

    model_config = ConfigDict(frozen=True, extra="forbid")
