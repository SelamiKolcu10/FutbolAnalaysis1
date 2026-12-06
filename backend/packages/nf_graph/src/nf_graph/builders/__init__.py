"""Graf kurucular. Alt modüllerin içe aktarılması kurucuları registry'ye kaydeder.

Yeni kurucu = bu klasöre yeni dosya + `@builders.register(...)` + aşağıdaki import listesine ekleme.
"""

from nf_graph.builders import (  # noqa: F401  (kayıt yan etkisi)
    club_style,
    club_transfer,
    cover_network,
    defensive_chain,
    marking,
    pass_network,
    player_zone,
    zone_flow,
)
from nf_graph.builders.common import PASS_TYPES as PASS_TYPES_PUBLIC
from nf_graph.builders.common import BuilderFn, build, builders, pair_minutes

__all__ = ["PASS_TYPES_PUBLIC", "BuilderFn", "build", "builders", "pair_minutes"]
