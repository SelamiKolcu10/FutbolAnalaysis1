"""SkillCorner kimliklerini kanonik kimliklere çevirir (ADR 0002: sağlayıcı önekli kimlik)."""

PROVIDER = "skillcorner"


def skillcorner_id(value: int | str) -> str:
    """SkillCorner sayısal kimliği → kanonik kimlik, örn. 1802 → "skillcorner:1802"."""
    return f"{PROVIDER}:{value}"


def external_ids(value: int | str) -> dict[str, str]:
    return {PROVIDER: str(value)}
