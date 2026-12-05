"""Analiz motorları. Graf katmanını ve metrik kütüphanesini kullanır; G/Ç yapmaz.

Alt paketlerin içe aktarılması motorları `engines` kayıt defterine kaydeder.
"""

from nf_engines import fit, irreplaceability, market, role, similarity, synergy  # noqa: F401  (kayıt yan etkisi)
from nf_engines.common import PhaseGroup, engines

__all__ = ["PhaseGroup", "engines"]
