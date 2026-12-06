"""Transfermarkt açık veri seti adaptörü: oyuncu, kulüp, transfer ve piyasa değeri."""

from nf_adapters.transfermarkt.identity import match_players, match_teams, remap_transfers
from nf_adapters.transfermarkt.read import (
    load_clubs,
    load_players,
    load_transfers,
    load_valuations,
)

__all__ = [
    "load_clubs",
    "load_players",
    "load_transfers",
    "load_valuations",
    "match_players",
    "match_teams",
    "remap_transfers",
]
