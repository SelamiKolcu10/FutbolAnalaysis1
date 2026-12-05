"""Sağlayıcılar arası kimlik eşleme: Transfermarkt ↔ kanonik (ör. Wyscout) oyuncu ve kulüpler.

- Oyuncu: doğum tarihi aynı ve Transfermarkt adındaki tüm sözcükler (aksan ve büyük/küçük harf
  normalize) diğer addaki sözcükler arasında. Aynı doğum tarihinde tek aday kalmalı; belirsizse
  eşleme yapılmaz (yanlış eşleme, eksik eşlemeden kötüdür).
- Kulüp: ad sözcüklerinden "fc", "club" gibi ekler atılır; benzerlik ≥ 0.8 ve tek en iyi aday.
"""

import unicodedata
from collections.abc import Mapping, Sequence
from difflib import SequenceMatcher

from nf_core import Player, Team, Transfer

_CLUB_NOISE = frozenset(
    {
        "fc", "cf", "afc", "club", "football", "futbol", "sc", "ac", "ssc", "de", "the",
        "1.", "sv", "vfb", "vfl", "tsg", "rcd", "ud", "cd", "sd", "rc",
    }
)  # fmt: skip


def _tokens(name: str) -> list[str]:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return [t for t in ascii_name.lower().replace("-", " ").split() if t]


def match_players(canonical: Sequence[Player], transfermarkt: Sequence[Player]) -> dict[str, str]:
    by_birth: dict[object, list[Player]] = {}
    for p in canonical:
        if p.birth_date is not None:
            by_birth.setdefault(p.birth_date, []).append(p)
    mapping: dict[str, str] = {}
    for tm in transfermarkt:
        if tm.birth_date is None:
            continue
        wanted = set(_tokens(tm.name))
        # aynı kimliğin kopyaları (her lig yüklemesinde bir kayıt) tek aday sayılır
        hits = {
            p.player_id for p in by_birth.get(tm.birth_date, []) if wanted <= set(_tokens(p.name))
        }
        if len(hits) == 1:
            mapping[tm.player_id] = hits.pop()
    return mapping


def _club_key(name: str) -> str:
    return " ".join(t for t in _tokens(name) if t not in _CLUB_NOISE)


def match_teams(
    canonical: Sequence[Team], transfermarkt: Sequence[Team], *, min_ratio: float = 0.8
) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for tm in transfermarkt:
        key = _club_key(tm.name)
        scored = sorted(
            ((SequenceMatcher(None, key, _club_key(c.name)).ratio(), c.team_id) for c in canonical),
            reverse=True,
        )
        if not scored or scored[0][0] < min_ratio:
            continue
        if len(scored) > 1 and scored[1][0] == scored[0][0]:
            continue  # eşit iki aday: belirsiz
        mapping[tm.team_id] = scored[0][1]
    return mapping


def remap_transfers(
    transfers: Sequence[Transfer], *, players: Mapping[str, str], teams: Mapping[str, str]
) -> list[Transfer]:
    """Eşlenen kimlikleri kanonik olanla değiştirir; eşlenmeyen Transfermarkt kimliği kalır."""
    return [
        t.model_copy(
            update={
                "player_id": players.get(t.player_id, t.player_id),
                "from_team_id": teams.get(t.from_team_id, t.from_team_id)
                if t.from_team_id
                else None,
                "to_team_id": teams.get(t.to_team_id, t.to_team_id),
            }
        )
        for t in transfers
    ]
