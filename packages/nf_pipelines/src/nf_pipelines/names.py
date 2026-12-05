"""İş akışlarının ortak ad yardımcıları: kanonik depodan oyuncu/takım adları ve aksansız arama."""

import unicodedata

from nf_core import Player, Team
from nf_storage.canonical import CanonicalParquetStore


def fold(text: str) -> str:
    """Aksan ve büyük/küçük harf duyarsız arama için sadeleştirir."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def load_names(store: CanonicalParquetStore) -> tuple[list[Player], dict[str, str], dict[str, str]]:
    """(oyuncular, oyuncu adı, takım adı)."""
    players = [p for p in store.read("players") if isinstance(p, Player)]
    teams = {t.team_id: t.name for t in store.read("teams") if isinstance(t, Team)}
    return players, {p.player_id: p.name for p in players}, teams


def short(name: str, limit: int = 16) -> str:
    """Çizim etiketi: uzun adlar "A. Soyad" biçimine kısaltılır."""
    tokens = name.split()
    if len(name) <= limit or len(tokens) < 2:
        return name
    return f"{tokens[0][0]}. {tokens[-1]}"
