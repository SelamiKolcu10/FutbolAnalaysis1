"""Zenginleştirici kayıt defteri: her zenginleştirici adı ve sürümüyle kaydolur (ilke 5, 7)."""

from collections.abc import Callable

from nf_core import MatchData, Registry

# İlk argüman MatchData; ek parametreler (kurallar, fit edilmiş model) zenginleştiriciye özgü
Enricher = Callable[..., MatchData]

enrichers: Registry[Enricher] = Registry[Enricher]("enricher")
