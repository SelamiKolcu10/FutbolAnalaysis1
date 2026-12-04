"""Zenginleştirici kayıt defteri: her zenginleştirici adı ve sürümüyle kaydolur (ilke 5, 7)."""

from collections.abc import Callable

from nf_core import MatchData, Registry

Enricher = Callable[[MatchData], MatchData]

enrichers: Registry[Enricher] = Registry[Enricher]("enricher")
