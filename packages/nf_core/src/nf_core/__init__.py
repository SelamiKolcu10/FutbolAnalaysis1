"""netfootball çekirdeği: kanonik model, sözleşmeler, registry. G/Ç yapmaz."""

__version__ = "0.1.0"

from nf_core.capabilities import Capability, missing_capabilities
from nf_core.models import (
    Appearance,
    CanonicalModel,
    Competition,
    Match,
    Player,
    Season,
    Team,
)

__all__ = [
    "Appearance",
    "CanonicalModel",
    "Capability",
    "Competition",
    "Match",
    "Player",
    "Season",
    "Team",
    "__version__",
    "missing_capabilities",
]
