"""Takımların görsel kimliği: kısa kod + kulüp renkleri (arma değil; armalar tescilli marka).

Kimlikler pakette duran `team_identity.json` dosyasından okunur (anahtar kanonik `team_id`).
Dosyada olmayan takım için addan türetilmiş, deterministik bir yedek kimlik verilir.
"""

import colorsys
import hashlib
import json
import unicodedata
from functools import cache
from importlib import resources

from pydantic import BaseModel, ConfigDict


class TeamIdentity(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str  # 3 karakter, büyük harf (ör. "LIV")
    primary_color: str  # "#rrggbb"
    secondary_color: str


@cache
def team_identities() -> dict[str, TeamIdentity]:
    raw = resources.files(__package__).joinpath("team_identity.json").read_text(encoding="utf-8")
    teams = json.loads(raw)["teams"]
    return {team_id: TeamIdentity.model_validate(v) for team_id, v in teams.items()}


def _ascii_letters(name: str) -> str:
    decomposed = unicodedata.normalize("NFKD", name)
    return "".join(c for c in decomposed if c.isascii() and c.isalnum()).upper()


def _fallback(name: str) -> TeamIdentity:
    digest = hashlib.sha256(name.encode("utf-8")).digest()
    hue = int.from_bytes(digest[:2], "big") / 65535
    r, g, b = colorsys.hls_to_rgb(hue, 0.42, 0.55)
    color = "#" + "".join(f"{round(v * 255):02x}" for v in (r, g, b))
    return TeamIdentity(
        code=_ascii_letters(name)[:3] or "---", primary_color=color, secondary_color="#ffffff"
    )


def identity_for(team_id: str, name: str) -> TeamIdentity:
    """Kayıtlı kimlik; yoksa addan türetilen yedek (aynı ad → aynı kod ve renk)."""
    return team_identities().get(team_id) or _fallback(name)
