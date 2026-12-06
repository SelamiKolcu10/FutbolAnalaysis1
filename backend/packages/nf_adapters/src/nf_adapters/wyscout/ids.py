"""Wyscout kimliklerini kanonik kimliklere çevirir (ADR 0002: sağlayıcı önekli kimlik)."""

PROVIDER = "wyscout"


def wyscout_id(value: int | str) -> str:
    """Wyscout sayısal kimliği → kanonik kimlik, örn. 364 → "wyscout:364"."""
    return f"{PROVIDER}:{value}"


def external_ids(value: int | str) -> dict[str, str]:
    return {PROVIDER: str(value)}
