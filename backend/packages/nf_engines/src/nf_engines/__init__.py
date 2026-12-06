"""Analiz motorları. Graf katmanını ve metrik kütüphanesini kullanır; G/Ç yapmaz.

Alt paketlerin içe aktarılması motorları `engines` kayıt defterine kaydeder.
"""

from nf_engines import (  # noqa: F401  (kayıt yan etkisi)
    fit,
    irreplaceability,
    market,
    match_report,
    recommendation,
    replacement,
    role,
    similarity,
    synergy,
)
from nf_engines.common import PhaseGroup, PositionLevel, engines

__all__ = ["PhaseGroup", "PositionLevel", "engines"]
