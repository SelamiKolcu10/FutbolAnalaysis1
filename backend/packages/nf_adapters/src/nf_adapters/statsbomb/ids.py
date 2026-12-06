"""StatsBomb kimliklerini kanonik kimliklere çevirir (ADR 0002: sağlayıcı önekli kimlik)."""

PROVIDER = "statsbomb"


def statsbomb_id(value: int | str) -> str:
    """StatsBomb sayısal kimliği → kanonik kimlik, örn. 904 → "statsbomb:904"."""
    return f"{PROVIDER}:{value}"


def external_ids(value: int | str) -> dict[str, str]:
    return {PROVIDER: str(value)}
